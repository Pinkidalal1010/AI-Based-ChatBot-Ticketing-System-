"""
NLP Processor for College AI Chatbot Ticketing System
Uses NLTK for text preprocessing + keyword-based classification
"""

import re
import string

# Try to use NLTK, fallback to basic processing if not available
try:
    import nltk
    nltk.download('stopwords', quiet=True)
    nltk.download('punkt', quiet=True)
    nltk.download('punkt_tab', quiet=True)
    from nltk.corpus import stopwords
    from nltk.tokenize import word_tokenize
    NLTK_AVAILABLE = True
except Exception:
    NLTK_AVAILABLE = False


# ─── Extended Knowledge Base ─────────────────────────────────────────────────

KNOWLEDGE_BASE = {
    "wifi": {
    "keywords": ["wifi", "internet", "network", "connection", "connectivity",
                 "online", "lan", "bandwidth", "slow internet", "no internet",
                 "disconnected", "hotspot", "router", "portal login",
                 "hostel wifi", "hostel internet", "hostel network"],  
        "solution": (
            "Here are steps to fix your WiFi/Internet issue:\n"
            "1. Restart your device and try reconnecting.\n"
            "2. Forget the campus WiFi network and reconnect fresh.\n"
            "3. Try using the correct credentials: Username = your roll number, Password = your date of birth (DDMMYYYY).\n"
            "4. Check if you've exceeded your daily data quota (usually resets at midnight).\n"
            "5. If on a wired LAN, ensure the ethernet cable is properly plugged in.\n"
            "6. Visit the IT Help Desk (Room 101, Admin Block) between 9AM-5PM.\n"
            "Contact: it-support@college.edu | Ext: 1001"
        ),
        "department": "IT Support",
        "priority": "High"
    },

    "hostel": {
        "keywords": ["hostel", "room", "warden", "dormitory", "accommodation",
                     "roommate", "bed", "mess", "canteen food", "hostel room",
                     "water", "electricity", "fan", "ac", "maintenance", "leakage",
                     "cleanliness", "washroom", "bathroom", "toilet"],
        "solution": (
            "For hostel-related issues, please try the following:\n"
            "1. First speak with your floor warden — they handle day-to-day room issues.\n"
            "2. For maintenance (fan, water, electricity), fill a maintenance request at the hostel office.\n"
            "3. For room change requests, submit a written application to the Chief Warden.\n"
            "4. For mess/food quality complaints, contact the Mess Committee.\n"
            "5. Emergency contact: Hostel Office — Ext: 2001 (available 24/7).\n"
            "Contact: hostel@college.edu"
        ),
        "department": "Hostel Department",
        "priority": "Medium"
    },

    "fee": {
        "keywords": ["fee", "fees", "payment", "refund", "scholarship", "tuition",
                     "challan", "receipt", "due", "fine", "pending", "transaction",
                     "bank", "online payment", "portal payment", "fee waiver",
                     "installment", "late fee", "finance"],
        "solution": (
            "For fee/payment issues:\n"
            "1. Log in to the student portal → Finance section to check your fee status.\n"
            "2. If a payment failed, wait 5-7 working days for automatic refund to your bank account.\n"
            "3. For a fee receipt/challan, download it from portal → Finance → Payment History.\n"
            "4. For fee waivers or installment requests, visit the Accounts Office with supporting documents.\n"
            "5. Scholarship students: Contact the Scholarship Cell for disbursement issues.\n"
            "Contact: accounts@college.edu | Ext: 3001 | Timing: 10AM-3PM (Mon-Fri)"
        ),
        "department": "Accounts Department",
        "priority": "High"
    },

    "exam": {
        "keywords": ["exam", "examination", "result", "marks", "grade", "gpa", "cgpa",
                     "revaluation", "paper", "hall ticket", "admit card", "backlog",
                     "supplementary", "arrear", "fail", "pass", "semester", "internal",
                     "external", "attendance shortage", "detention"],
        "solution": (
            "For examination-related issues:\n"
            "1. Results are published on the student portal under Examination → Results.\n"
            "2. For result discrepancies, apply for revaluation within 15 days of result publication.\n"
            "3. Hall tickets are available on the portal 10 days before exams.\n"
            "4. For attendance shortage, submit a medical/genuine reason letter to your HOD.\n"
            "5. Backlog students: Contact Exam Cell directly for supplementary exam schedule.\n"
            "Contact: examcell@college.edu | Ext: 4001"
        ),
        "department": "Examination Cell",
        "priority": "High"
    },

    "library": {
        "keywords": ["library", "book", "journal", "reference", "borrow", "return",
                     "fine", "library card", "digital library", "e-library",
                     "research paper", "isbn", "overdue", "renew", "reading room"],
        "solution": (
            "For library-related issues:\n"
            "1. Book renewal: Log in to the library portal → My Books → Renew (up to 2 times).\n"
            "2. For book availability, search on the library portal or OPAC system.\n"
            "3. Library fine: Pay at the library counter or online portal under Finance → Library Fine.\n"
            "4. Digital library access: Use your institutional email to access IEEE, Springer, and JSTOR.\n"
            "5. For lost library cards, apply for a duplicate at the library counter (₹50 fee).\n"
            "Contact: library@college.edu | Ext: 5001 | Open: 8AM-9PM"
        ),
        "department": "Library Department",
        "priority": "Low"
    },

    "admission": {
        "keywords": ["admission", "enrollment", "registration", "transfer", "lateral entry",
                     "certificate", "migration", "tc", "bonafide", "noc", "documents",
                     "id card", "student id", "provisional", "original certificate"],
        "solution": (
            "For admission/enrollment issues:\n"
            "1. For document submission, visit the Admission Office with originals + photocopies.\n"
            "2. Bonafide/TC/NOC certificates: Apply online at portal → Certificates → Apply.\n"
            "3. ID card issues: Contact the Admission Office (takes 3-5 working days).\n"
            "4. For transfer certificate requests, give 15 days' notice in writing.\n"
            "5. Course registration/enrollment issues: Contact your department coordinator.\n"
            "Contact: admissions@college.edu | Ext: 6001"
        ),
        "department": "Admission Office",
        "priority": "Medium"
    },

    "transport": {
        "keywords": ["bus", "transport", "vehicle", "route", "driver", "conductor",
                     "bus pass", "shuttle", "cab", "auto", "timing", "late bus",
                     "bus number", "pickup", "drop", "transport fee"],
        "solution": (
            "For transport-related issues:\n"
            "1. Bus route and timing schedules are available on the college website → Transport.\n"
            "2. For bus pass issues, visit the Transport Office with your fee receipt.\n"
            "3. If the bus is consistently late, report it to the Transport Officer.\n"
            "4. For new route requests, submit a written request with a minimum of 10 student signatures.\n"
            "5. Emergency transport: Contact Transport Office — Ext: 7001.\n"
            "Contact: transport@college.edu"
        ),
        "department": "Transport Department",
        "priority": "Medium"
    },

    "placement": {
        "keywords": ["placement", "job", "internship", "company", "campus recruitment",
                     "offer letter", "salary", "interview", "resume", "cv", "career",
                     "tcs", "infosys", "wipro", "hr", "aptitude", "drive", "ppo",
                     "training", "placement cell"],
        "solution": (
            "For placement/career-related queries:\n"
            "1. Upcoming placement drives are listed on the Placement Portal → Schedule.\n"
            "2. Register for drives at portal → Placement → Register (before deadline).\n"
            "3. For resume help, visit the Placement Cell for free resume review sessions (every Friday 2-4PM).\n"
            "4. For offer letter / joining letter queries, contact your placement coordinator.\n"
            "5. Pre-placement offers (PPO): Contact HR coordinator with your internship completion certificate.\n"
            "Contact: placement@college.edu | Ext: 8001"
        ),
        "department": "Placement Cell",
        "priority": "High"
    },

    "medical": {
        "keywords": ["medical", "health", "doctor", "hospital", "sick", "clinic",
                     "medicine", "fever", "injury", "accident", "ambulance", "insurance",
                     "medical certificate", "leave", "health card"],
        "solution": (
            "For medical/health-related issues:\n"
            "1. Campus medical center is open 24/7 for emergencies. Location: Ground Floor, Main Block.\n"
            "2. For medical leave, get a certificate from the campus doctor and submit to your HOD.\n"
            "3. Student health insurance: Visit the Admin Office with your ID card to file claims.\n"
            "4. Emergency ambulance: Call Ext: 9001 or 108 (national emergency).\n"
            "5. Regular check-up: Available every Tuesday and Thursday, 10AM-12PM (free for students).\n"
            "Contact: medicalcenter@college.edu | Emergency: 9001"
        ),
        "department": "Medical Center",
        "priority": "High"
    },

    "sports": {
        "keywords": ["sports", "cricket", "football", "basketball", "volleyball",
                     "gym", "ground", "court", "tournament", "event", "cultural",
                     "fest", "club", "nss", "ncc", "extracurricular", "activity"],
        "solution": (
            "For sports/extracurricular queries:\n"
            "1. Sports ground/court booking: Apply at the Sports Office 2 days in advance.\n"
            "2. For gym access, register at the Sports Office with your student ID (free for all students).\n"
            "3. Sports equipment can be borrowed from the Sports Room (Room 201, Sports Block) with ID card.\n"
            "4. For inter-college tournament participation, contact your Sports Coordinator.\n"
            "5. Cultural/club events: Contact the Student Affairs Office.\n"
            "Contact: sports@college.edu | Ext: 1101"
        ),
        "department": "Sports & Student Affairs",
        "priority": "Low"
    },

    "portal": {
        "keywords": ["portal", "login", "password", "username", "account", "otp",
                     "email", "student email", "forgot password", "access", "blocked",
                     "erp", "lms", "moodle", "online platform", "software"],
        "solution": (
            "For portal/login issues:\n"
            "1. Default credentials: Username = Roll Number, Password = DOB (DDMMYYYY).\n"
            "2. Forgot password: Click 'Forgot Password' on the portal and use your college email.\n"
            "3. If account is locked (after 5 failed attempts), contact IT Support to unlock.\n"
            "4. For LMS/Moodle access issues, contact your course faculty directly.\n"
            "5. College email not working: Visit IT Help Desk with your student ID.\n"
            "Contact: it-support@college.edu | Ext: 1001"
        ),
        "department": "IT Support",
        "priority": "High"
    },

    "scholarship": {
        "keywords": ["scholarship", "stipend", "merit", "need based", "government",
                     "state scholarship", "central scholarship", "nsp", "obc", "sc",
                     "st", "ews", "financial aid", "grant", "fellowship"],
        "solution": (
            "For scholarship-related queries:\n"
            "1. For government scholarships (NSP, State), check the official scholarship portal.\n"
            "2. Submit required documents (income certificate, caste certificate, marks sheet) to the Scholarship Cell.\n"
            "3. Track scholarship status at your state government's scholarship portal.\n"
            "4. For college merit scholarships, check the notice board or portal → Scholarships.\n"
            "5. Scholarship Cell timings: Mon-Fri, 11AM-3PM.\n"
            "Contact: scholarship@college.edu | Ext: 3002"
        ),
        "department": "Scholarship Cell",
        "priority": "High"
    },

    "canteen": {
        "keywords": ["canteen", "food", "cafeteria", "meal", "lunch", "dinner",
                     "breakfast", "quality", "hygiene", "price", "menu", "vendor",
                     "mess food", "tiffin", "water cooler", "drinking water"],
        "solution": (
            "For canteen/food-related complaints:\n"
            "1. Report food quality issues to the Canteen Supervisor directly or fill the feedback form.\n"
            "2. For hygiene complaints, contact the Student Affairs Office — serious complaints are escalated.\n"
            "3. Mess menu is fixed monthly — suggestions can be submitted to the Mess Committee.\n"
            "4. Drinking water issues: Report to Hostel Office (for hostel) or Admin Office (for campus).\n"
            "5. Special dietary requirements: Contact the Mess In-charge in writing.\n"
            "Contact: studentaffairs@college.edu | Ext: 1201"
        ),
        "department": "Student Affairs",
        "priority": "Medium"
    }
}


# ─── NLP Functions ─────────────────────────────────────────────────────────────

def preprocess_text(text: str) -> list[str]:
    """Clean and tokenize text using NLTK or fallback."""
    text = text.lower().strip()
    text = re.sub(r'[^\w\s]', ' ', text)  # remove punctuation

    if NLTK_AVAILABLE:
        try:
            tokens = word_tokenize(text)
            stop_words = set(stopwords.words('english'))
            # keep important negations
            stop_words.discard('not')
            stop_words.discard('no')
            tokens = [t for t in tokens if t not in stop_words and len(t) > 1]
            return tokens
        except Exception:
            pass

    # Fallback: simple split
    basic_stops = {'i', 'me', 'my', 'the', 'a', 'an', 'is', 'it', 'in',
                   'on', 'at', 'to', 'for', 'of', 'and', 'or', 'but',
                   'am', 'are', 'was', 'were', 'be', 'been', 'have', 'has',
                   'do', 'does', 'did', 'will', 'would', 'could', 'should'}
    return [w for w in text.split() if w not in basic_stops and len(w) > 1]


def classify_issue(message: str) -> tuple[str, str, str, str]:
    """
    Classify student issue using NLP keyword matching.
    Returns: (category, department, priority, solution)
    """
    tokens = preprocess_text(message)
    message_lower = message.lower()

    scores = {}

    for category, data in KNOWLEDGE_BASE.items():
        score = 0
        for keyword in data["keywords"]:
            # phrase match in original message (higher weight)
            if keyword in message_lower:
                score += 2
            # token match
            keyword_tokens = keyword.split()
            if any(kt in tokens for kt in keyword_tokens):
                score += 1
        if score > 0:
            scores[category] = score

    if not scores:
        return (
            "General",
            "Administration",
            "Medium",
            "I couldn't find a specific solution for your issue. A support ticket will be created and our team will contact you within 24 hours."
        )

    best_category = max(scores, key=scores.get)
    data = KNOWLEDGE_BASE[best_category]

    return (
        best_category.title(),
        data["department"],
        data["priority"],
        data["solution"]
    )


def extract_keywords(message: str) -> list[str]:
    """Extract important keywords from message for display."""
    tokens = preprocess_text(message)
    # Filter short tokens and return top 5
    return [t for t in tokens if len(t) > 3][:5]


def get_all_categories() -> list[str]:
    """Return list of all supported categories."""
    return [data["department"] for data in KNOWLEDGE_BASE.values()]
