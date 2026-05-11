import requests

API = "http://localhost:8000"
KEY = "change-me"

payload = {
    "filename_prefix": "test_summary",
    "booklet": {
        "title": "مساعد الطالب",
        "subject": "لغتي الجميلة",
        "grade": "الصف الخامس الابتدائي",
        "term": "الفصل الدراسي الثاني",
        "unit": "الوطن ولاء وعطاء",
        "cover": {
            "title": "مساعد الطالب",
            "subject": "لغتي الجميلة",
            "grade": "الصف الخامس الابتدائي",
            "term": "الفصل الدراسي الثاني",
            "unit": "الوطن ولاء وعطاء",
            "beneficiary": "الطالب",
            "expected_time": "20 دقيقة",
            "prepared_by": "مساعد الطالب - نسخة تدريبية"
        },
        "welcome": {
            "title": "مرحبًا يا بطل، أنا صديقك ناجح",
            "intro": "سنراجع الوحدة بطريقة سهلة وممتعة.",
            "instructions": ["اجلس في مكان هادئ", "اقرأ أكثر من مرة", "حل الأسئلة"]
        },
        "content_map": [
            {"title": "النصوص", "description": "الاستماع والقراءة"},
            {"title": "القواعد", "description": "الصنف اللغوي والهمزات والنحو"}
        ],
        "sections": [
            {
                "title": "الفكرة الكبرى",
                "summary": "حب الوطن يظهر في العمل والمحافظة والالتزام.",
                "key_points": ["الوطن أمن وانتماء", "الطالب يخدم وطنه بالعلم"],
                "definitions": [{"term": "الانتماء", "definition": "شعور الإنسان بأنه جزء من وطنه"}],
                "examples": ["المحافظة على المدرسة", "احترام النظام"],
                "remember": ["حب الوطن فعل قبل أن يكون كلامًا"],
                "warnings": ["لا تحفظ دون فهم"]
            }
        ],
        "review_questions": [
            {"question": "كيف نخدم الوطن؟", "answer": "بالعلم والعمل والمحافظة عليه"}
        ],
        "study_plan": [
            {"day": "اليوم الأول", "topic": "الفكرة العامة", "task": "قراءة وتلخيص"}
        ]
    }
}

r = requests.post(f"{API}/create-summary-files", headers={"x-api-key": KEY}, json=payload)
r.raise_for_status()
open("test_summary_package.zip", "wb").write(r.content)
print("Saved test_summary_package.zip")
