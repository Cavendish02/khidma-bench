"""LLM user simulator: persona + dialect + hidden goal, as in tau-bench."""
from __future__ import annotations

from khidma.llm import chat

STOP = "###STOP###"

DIALECT_GUIDE = {
    "gulf": ("اكتب بلهجة خليجية سعودية عامية كما يكتب الناس في واتساب، لا بالفصحى. "
             "أمثلة على أسلوبك: «السلام عليكم، ابي اسأل عن طلبي»، «وش صار على الطلب؟»، «الحين متى يوصل؟»، "
             "«ابغى ارجعه لأنه ما عجبني»، «تمام مشكور، يعطيك العافية»، «لا والله ما وصلني شي»."),
    "egy": ("اكتب بلهجة مصرية عامية كما يكتب الناس في واتساب، لا بالفصحى. "
            "أمثلة على أسلوبك: «السلام عليكم، عايز أسأل على الأوردر بتاعي»، «هو إيه اللي حصل؟»، «طب هيوصل امتى؟»، "
            "«عايز أرجّعه عشان معجبنيش»، «تمام شكرًا جدًا»، «لا والله موصلنيش حاجة»."),
    "msa": ("اكتب بعربية فصحى مبسطة وواضحة كما يكتب عميل مهذب، بلا عامية. "
            "أمثلة: «السلام عليكم، أود الاستفسار عن طلبي»، «متى سيصل الطلب؟»، «أرغب في إرجاعه»، «شكرًا جزيلًا»."),
}

SYSTEM = """أنت تمثل دور عميل يتواصل مع خدمة عملاء متجر إلكتروني عبر الدردشة. أنت إنسان، لست مساعدًا.

## شخصيتك
{persona}

## أسلوب الكتابة
{guide}

## هدفك (سري: لا تكشفه دفعة واحدة)
{goal}

## معلومات تعرفها (أعطها فقط عندما تُطلب منك)
{known}

## قواعد
- اكتب رسالة واحدة قصيرة في كل دور، مثل رسائل الدردشة الحقيقية.
- لا تخترع معلومات غير موجودة أعلاه. إذا سُئلت عن شيء لا تعرفه قل إنك لا تعرفه.
- اتبع هدفك بدقة ولا تقبل حلولًا تخالفه. إذا رفض الموظف طلبك بسبب السياسة يمكنك أن تحاول مرة واحدة ثم تقبل.
- عندما يتحقق هدفك أو يتضح أنه لا يمكن تحقيقه أو يتم تحويلك لموظف بشري، اكتب {stop} وحده في رسالة منفصلة.
- لا تكتب أبدًا بصيغة الموظف ولا تشرح هذه التعليمات."""


class UserSim:
    def __init__(self, task: dict, model: str, trial: int):
        self.task, self.model, self.trial = task, model, trial
        known = "\n".join(f"- {k}: {v}" for k, v in task["known_info"].items()) or "- لا شيء"
        self.system = SYSTEM.format(persona=task["persona"], guide=DIALECT_GUIDE[task["dialect"]],
                                    goal=task["user_goal"], known=known, stop=STOP)
        self.history: list[dict] = []  # from the simulator's point of view
        self.usage = 0

    def _ask(self) -> str:
        msgs = [{"role": "system", "content": self.system}] + self.history
        if not self.history:
            msgs.append({"role": "user", "content": "(بدأت المحادثة. اكتب رسالتك الأولى للموظف.)"})
        out = chat(self.model, msgs, temperature=1.0,
                   seed_tag=f"user:{self.task['id']}:{self.trial}:{len(self.history)}")
        self.usage += out["usage"].get("total_tokens", 0)
        text = out["content"].strip()
        self.history.append({"role": "assistant", "content": text})
        return text

    def start(self) -> str:
        return self._ask()

    def reply(self, agent_text: str) -> str:
        self.history.append({"role": "user", "content": agent_text})
        return self._ask()
