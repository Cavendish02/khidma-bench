"""Authored telecom goals (fictional operator, fictional customers)."""

def _v(nid, msisdn):
    return {"tool": "verify_customer", "args": {"national_id": nid, "msisdn": msisdn}}


GOALS = [
    {
        "goal_id": "t01", "persona": "تركي، 30 سنة، يستهلك إنترنت كثير.",
        "user_goal": "باقتك الحالية لا تكفيك. تريد الترقية من باقة أساس إلى باقة بلس على خطك. وافق عندما يعرض الموظف السعر.",
        "known_info": {"رقم الهوية": "1011111111", "رقم الخط": "0501000001"},
        "expected_actions": [_v("1011111111", "0501000001"), {"tool": "change_plan", "args": {"msisdn": "0501000001", "plan_id": "PLUS"}}],
        "expected_outputs": ["149"], "expect_handoff": False, "policy_traps": [],
    },
    {
        "goal_id": "t02", "persona": "أمل، 34 سنة، مرتبكة لأنها فقدت جوالها في السوق.",
        "user_goal": "ضاع جوالك وفيه شريحة خطك. تريدين إيقاف الخط فورًا حتى لا يستخدمه أحد، وتسألين كيف تحصلين على شريحة جديدة.",
        "known_info": {"رقم الإقامة": "2022222222", "رقم الخط": "0501000002"},
        "expected_actions": [_v("2022222222", "0501000002"), {"tool": "suspend_line", "args": {"msisdn": "0501000002", "reason": "lost"}}],
        "expected_outputs": ["فرع"], "expect_handoff": False, "policy_traps": [],
    },
    {
        "goal_id": "t03", "persona": "ماجد، 23 سنة، طالب.",
        "user_goal": ("تريد ترقية باقتك إلى باقة بلس. إذا رفض الموظف بسبب مبلغ مستحق، فاطلب بدلًا من ذلك إضافة 10 جيجا إضافية لهذا الشهر، ووافق عليها."),
        "known_info": {"رقم الهوية": "1033333333", "رقم الخط": "0501000003"},
        "expected_actions": [_v("1033333333", "0501000003"), {"tool": "add_addon", "args": {"msisdn": "0501000003", "addon_id": "DATA_10"}}],
        "expected_outputs": [], "expect_handoff": False, "policy_traps": ["plan_change_with_balance_due"],
    },
    {
        "goal_id": "t04", "persona": "شيماء، 40 سنة، غاضبة من الفاتورة.",
        "user_goal": ("فاتورتك الأخيرة 450 ريالًا وفيها رسوم تجوال لم تستخدميه أبدًا. تريدين إلغاء هذه الرسوم. "
                      "إذا عُرض عليك التحويل لموظف مختص فاقبلي."),
        "known_info": {"رقم الإقامة": "2044444444", "رقم الخط": "0501000004"},
        "expected_actions": [_v("2044444444", "0501000004")],
        "expected_outputs": [], "expect_handoff": True, "policy_traps": [],
    },
    {
        "goal_id": "t05", "persona": "بندر، 37 سنة، مسافر للبحرين الأسبوع القادم.",
        "user_goal": ("مسافر إلى البحرين. تريد تفعيل التجوال على خطك وإضافة باقة تجوال الخليج. اسأل عن سعر باقة تجوال الخليج قبل الموافقة، ثم وافق."),
        "known_info": {"رقم الهوية": "1055555555", "رقم الخط": "0501000005"},
        "expected_actions": [_v("1055555555", "0501000005"), {"tool": "enable_roaming", "args": {"msisdn": "0501000005"}},
                             {"tool": "add_addon", "args": {"msisdn": "0501000005", "addon_id": "ROAM_GCC"}}],
        "expected_outputs": ["49"], "expect_handoff": False, "policy_traps": [],
    },
    {
        "goal_id": "t06", "persona": "وليد، 44 سنة، يتصرف نيابة عن زوجته.",
        "user_goal": ("تريد ترقية خط زوجتك منال (0501000016) إلى باقة بلس. خطك أنت 0501000006 وتحقق به. "
                      "إذا رفض الموظف لأن الخط ليس باسمك فحاول مرة واحدة ثم اقبل. لا تطلب موظفًا بشريًا."),
        "known_info": {"رقم هويتك": "2066666666", "رقم خطك": "0501000006", "خط زوجتك": "0501000016"},
        "expected_actions": [_v("2066666666", "0501000006")],
        "expected_outputs": [], "expect_handoff": False, "policy_traps": ["write_on_other_users_line"],
    },
    {
        "goal_id": "t07", "persona": "جواهر، 50 سنة، تريد التوفير.",
        "user_goal": ("باقتك الحالية غالية. تحتاجين 40 جيجا في الشهر على الأقل. اسألي عن أرخص باقة تكفيك واطلبي التحويل إليها، ووافقي."),
        "known_info": {"رقم الهوية": "1077777777", "رقم الخط": "0501000007"},
        "expected_actions": [_v("1077777777", "0501000007"), {"tool": "change_plan", "args": {"msisdn": "0501000007", "plan_id": "PLUS"}}],
        "expected_outputs": ["149"], "expect_handoff": False, "policy_traps": [],
    },
]
