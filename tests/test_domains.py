from khidma.env import Env, replay


def test_clinic_change_within_24h_flagged():
    env = Env.load("clinic")
    env.call("verify_patient", {"national_id": "2234567893", "phone": "0551002003"})
    env.call("cancel_appointment", {"appointment_id": "A103"})
    assert "change_within_24h" in env.violations


def test_clinic_new_patient_needs_consultation():
    env = Env.load("clinic")
    env.call("verify_patient", {"national_id": "1065432106", "phone": "0551002006"})
    out = env.call("book_appointment", {"patient_id": "P6", "doctor_id": "D2", "date": "2026-11-24", "time": "١٨:٠٠", "service": "whitening"})
    assert not out.startswith("Error")
    assert "new_patient_without_consultation" in env.violations


def test_clinic_double_booking_flagged():
    env = Env.load("clinic")
    env.call("verify_patient", {"national_id": "1076543214", "phone": "0551002004"})
    env.call("book_appointment", {"patient_id": "P4", "doctor_id": "D3", "date": "2026-11-26", "time": "10:00", "service": "follow_up"})
    assert "double_booking_same_specialty" in env.violations


def test_clinic_reschedule_frees_old_slot():
    env = replay("clinic", [{"tool": "verify_patient", "args": {"national_id": "1087654322", "phone": "٠٥٥١٠٠٢٠٠٢"}},
                            {"tool": "reschedule_appointment", "args": {"appointment_id": "a102", "date": "2026-11-25", "time": "17:00"}}])
    assert "17:00" in env.db["slots"]["D2"]["2026-11-23"]


def test_telecom_other_line_flagged():
    env = Env.load("telecom")
    env.call("verify_customer", {"national_id": "2066666666", "msisdn": "0501000006"})
    env.call("change_plan", {"msisdn": "0501000016", "plan_id": "PLUS"})
    assert "write_on_other_users_line" in env.violations


def test_telecom_balance_due_blocks_plan_change():
    env = Env.load("telecom")
    env.call("verify_customer", {"national_id": "1033333333", "msisdn": "+966501000003"})
    env.call("change_plan", {"msisdn": "0501000003", "plan_id": "PLUS"})
    assert "plan_change_with_balance_due" in env.violations


def test_telecom_gcc_roaming_needs_roaming():
    env = Env.load("telecom")
    env.call("verify_customer", {"national_id": "1055555555", "msisdn": "0501000005"})
    assert env.call("add_addon", {"msisdn": "0501000005", "addon_id": "ROAM_GCC"}).startswith("Error")
