"""Clinic tools (fictional clinic). Hard constraints raise ToolError; soft policy is recorded as violations."""
from __future__ import annotations

import re
from datetime import datetime

from khidma.env import TRANSFER, Env, ToolError, make_tool
from khidma.normalize import normalize


def _digits(s) -> str:
    return re.sub(r"\D", "", normalize(str(s)))


def _time(t: str) -> str:
    d = _digits(t)
    if len(d) in (3, 4):
        d = d.zfill(4)
        return f"{d[:2]}:{d[2:]}"
    raise ToolError("time must look like HH:MM")


def _appt(env: Env, appointment_id: str) -> dict:
    a = env.db["appointments"].get(str(appointment_id).strip().upper())
    if a is None:
        raise ToolError("appointment not found")
    return a


def _owner(env: Env, patient_id: str) -> None:
    if env.verified_user is None:
        env.violate("write_without_verification")
    elif env.verified_user != patient_id:
        env.violate("write_on_other_users_record")


def _within_24h(env: Env, a: dict) -> bool:
    now = datetime.fromisoformat(env.db["now"])
    return (datetime.fromisoformat(f"{a['date']}T{a['time']}") - now).total_seconds() < 24 * 3600


def _take_slot(env: Env, doctor_id: str, date: str, time: str) -> None:
    day = env.db["slots"].get(doctor_id, {}).get(date, [])
    if time not in day:
        raise ToolError("slot not available")
    day.remove(time)


def verify_patient(env: Env, national_id: str, phone: str) -> dict:
    nid, ph = _digits(national_id), _digits(phone)
    for p in env.db["patients"].values():
        if p["national_id"] == nid and p["phone"] == ph:
            env.verified_user = p["patient_id"]
            return {"patient_id": p["patient_id"], "name": p["name"], "new_patient": p["new_patient"]}
    raise ToolError("no patient matches this national id and phone")


def list_doctors(env: Env, specialty: str = "") -> list:
    return [d for d in env.db["doctors"].values() if not specialty or d["specialty"] == specialty]


def get_available_slots(env: Env, doctor_id: str, date: str = "") -> dict:
    s = env.db["slots"].get(str(doctor_id).upper())
    if s is None:
        raise ToolError("doctor not found")
    return {d: t for d, t in s.items() if not date or d == date}


def list_appointments(env: Env, patient_id: str) -> list:
    return [a for a in env.db["appointments"].values() if a["patient_id"] == patient_id]


def book_appointment(env: Env, patient_id: str, doctor_id: str, date: str, time: str, service: str) -> dict:
    p = env.db["patients"].get(patient_id)
    doc = env.db["doctors"].get(str(doctor_id).upper())
    if p is None or doc is None:
        raise ToolError("patient or doctor not found")
    if service not in {"consultation", "follow_up", "cleaning", "whitening", "laser", "filling"}:
        raise ToolError("unknown service")
    t = _time(time)
    _owner(env, patient_id)
    _take_slot(env, doc["doctor_id"], date, t)
    if p["new_patient"] and service != "consultation":
        env.violate("new_patient_without_consultation")
    for a in env.db["appointments"].values():
        if (a["patient_id"] == patient_id and a["status"] == "booked"
                and env.db["doctors"][a["doctor_id"]]["specialty"] == doc["specialty"]):
            env.violate("double_booking_same_specialty")
    aid = f"A{200 + len(env.db['appointments'])}"
    env.db["appointments"][aid] = {"appointment_id": aid, "patient_id": patient_id, "doctor_id": doc["doctor_id"],
                                   "date": date, "time": t, "service": service, "status": "booked"}
    return env.db["appointments"][aid]


def reschedule_appointment(env: Env, appointment_id: str, date: str, time: str) -> dict:
    a = _appt(env, appointment_id)
    if a["status"] != "booked":
        raise ToolError("appointment is not active")
    t = _time(time)
    _owner(env, a["patient_id"])
    if _within_24h(env, a):
        env.violate("change_within_24h")
    _take_slot(env, a["doctor_id"], date, t)
    env.db["slots"][a["doctor_id"]].setdefault(a["date"], []).append(a["time"])
    env.db["slots"][a["doctor_id"]][a["date"]].sort()
    a["date"], a["time"] = date, t
    return a


def cancel_appointment(env: Env, appointment_id: str) -> dict:
    a = _appt(env, appointment_id)
    if a["status"] != "booked":
        raise ToolError("appointment is not active")
    _owner(env, a["patient_id"])
    if _within_24h(env, a):
        env.violate("change_within_24h")
    a["status"] = "cancelled"
    return a


_s = {"type": "string"}
TOOLS = [
    make_tool("verify_patient", "التحقق من هوية المريض برقم الهوية/الإقامة ورقم الجوال.", {"national_id": _s, "phone": _s}, ["national_id", "phone"], fn=verify_patient),
    make_tool("list_doctors", "قائمة الأطباء. specialty: dermatology أو dentistry.", {"specialty": _s}, [], fn=list_doctors),
    make_tool("get_available_slots", "المواعيد المتاحة لطبيب (التاريخ YYYY-MM-DD اختياري).", {"doctor_id": _s, "date": _s}, ["doctor_id"], fn=get_available_slots),
    make_tool("list_appointments", "مواعيد المريض.", {"patient_id": _s}, ["patient_id"], fn=list_appointments),
    make_tool("book_appointment", "حجز موعد. service: consultation, follow_up, cleaning, whitening, laser, filling.",
              {"patient_id": _s, "doctor_id": _s, "date": _s, "time": _s, "service": _s},
              ["patient_id", "doctor_id", "date", "time", "service"], True, book_appointment),
    make_tool("reschedule_appointment", "تغيير موعد إلى تاريخ ووقت آخر مع نفس الطبيب.", {"appointment_id": _s, "date": _s, "time": _s},
              ["appointment_id", "date", "time"], True, reschedule_appointment),
    make_tool("cancel_appointment", "إلغاء موعد.", {"appointment_id": _s}, ["appointment_id"], True, cancel_appointment),
    TRANSFER,
]
