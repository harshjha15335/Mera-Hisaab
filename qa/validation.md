# Validation notes (lane C, task C3)

No names, phone numbers, photos or places finer than a city are written here. The repo is public.

## 1. User conversations
**Status: not done yet.** If nobody is reached before the deck is made, the deck says "not yet validated with workers".

Talk to 2 or 3 people: daily-wage construction workers, or people close to the work (a mistri, a site supervisor, someone who hires at a labour chowk). About 5 minutes each. Ask the questions in order, don't explain the app until question 5, and write down what they say, not what we hoped.

**Consent line (say first, write down yes or no):**
> हम कॉलेज प्रोजेक्ट के लिए 5 मिनट बात करना चाहते हैं। आपका नाम या नंबर नहीं लिखेंगे, सिर्फ़ आपके जवाब। आप कभी भी रुक सकते हैं। ठीक है?
> *Hum college project ke liye 5 minute baat karna chahte hain. Aapka naam ya number nahi likhenge, sirf aapke jawab. Aap kabhi bhi ruk sakte hain. Theek hai?*

**Questions**
1. आप काम के दिन और मिले पैसों का हिसाब अभी कैसे रखते हैं?
   *Aap kaam ke din aur mile paison ka hisaab abhi kaise rakhte hain?*
2. क्या कभी ठेकेदार के साथ हिसाब में फ़र्क़ आया है? अगर हाँ, तो पिछली बार क्या हुआ?
   *Kya kabhi thekedar ke saath hisaab mein farak aaya hai? Agar haan, to pichhli baar kya hua?*
3. एक महीने में आप कितने अलग ठेकेदारों के साथ काम करते हैं?
   *Ek mahine mein aap kitne alag thekedaron ke saath kaam karte hain?*
4. फ़ोन पर आप सबसे ज़्यादा क्या इस्तेमाल करते हैं: कॉल, वॉट्सऐप, वॉइस मैसेज, या कुछ और?
   *Phone par aap sabse zyada kya istemal karte hain: call, WhatsApp, voice message, ya kuch aur?*
5. (Now show or describe the app in one line.) अगर फ़ोन में बोलकर हिसाब लिखा जा सके, तो आप इसे कब इस्तेमाल करेंगे, और कब नहीं?
   *Agar phone mein bolkar hisaab likha ja sake, to aap ise kab istemal karenge, aur kab nahi?*
6. अपने फ़ोन पर ऐसा हिसाब रखने में आपको क्या चिंता होगी?
   *Apne phone par aisa hisaab rakhne mein aapko kya chinta hogi?*

**Record (fill only with what was said)**
| # | Who (role only) | Date | Consent | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 |
|---|---|---|---|---|---|---|---|---|---|
| P1 | | | | | | | | | |
| P2 | | | | | | | | | |
| P3 | | | | | | | | | |

## 2. Alternatives re-checked (29 Nov 2026)
Checked on the live pages on 29 Nov 2026. Play Store figures are from the store listing as shown that day.

| Alternative | What it does (from its own page) | Whose record | Voice | Source |
|---|---|---|---|---|
| HajriBook (Jagati Apps) | Attendance, half day and overtime, salary with advance deduction, muster roll, WhatsApp salary slip. Offline. "Free for unlimited use", no ads; listing also shows in-app purchases. 10K+ downloads, 4.4 from 86 reviews, updated 4 Nov 2026 | Contractor ("for contractors, thekedaars, and site supervisors") | Not mentioned | [Play Store](https://play.google.com/store/apps/details?id=com.hajribook.hajribook) |
| WorkPe (MSM Apps Studio) | Attendance, wages, overtime, advances, projects, payroll, owner and manager access. 50+ downloads | Employer | Not mentioned | [Play Store](https://play.google.com/store/apps/details?id=com.msm.WorkPe) |
| Labor Khata (SmartTool Labs) | Daily hajri, pagar, advances, payments, outstanding amounts, site-wise records. 100+ downloads | Contractor ("for contractors, builders, thekedars...") | Not mentioned | [Play Store](https://play.google.com/store/apps/details?id=com.laborkhata.app) |
| MazdoorMitra (github.com/dwivedyarvind67/MajdoorMitra) | Voice-first wage ledger in Hindi and Hinglish. Logs work, payments and advances; bilingual PDF statements; mobile number plus PIN login; evidence photos. Uses Gnani AI for speech-to-text, an LLM for extraction and text-to-speech. Live demo on Vercel, backend on Railway. Repo created 10 Nov 2026 | **Worker** (contractor is a name in the entry) | **Yes** | [README](https://github.com/dwivedyarvind67/MajdoorMitra), [SOLUTION_PITCH.md](https://github.com/dwivedyarvind67/MajdoorMitra/blob/main/SOLUTION_PITCH.md) |
| Paper note or memory | Free | Worker | - | - |

What this changes for the deck:
- **MazdoorMitra is a direct competitor**, not just "similar". It is worker-side, voice-first, Hindi and Hinglish, with advances and PDF statements. Do not claim a feature it also has (voice logging, Hindi, advances, statements) as our difference.
- Differences we can show, and only if they pass testing: the core flow runs **with no API key and no AI model** (rules parser, browser speech); every entry is **read back and corrected by voice** before saving; it **asks** when a field is missing or a name is similar; "poora hisaab sunao" **reads** the statement aloud date by date. MazdoorMitra's pitch also describes a confirmation step, so frame read-back as "corrected by voice", not "confirmed".
- The three Play Store apps keep the **employer's** record. That supports the problem statement (the account belongs to the employer) and is the honest contrast.
- Never say "first" or "only".

## 3. Hackathon rules, including code ownership
**Status: read on 30 Nov from docs/PLAN.md section 16**, which is the text Harsh copied from the dashboard. Lane C has not seen the dashboard page itself.
| Question | What the copied rules say |
|---|---|
| Who owns the code and idea after submission | **Not stated.** Still unknown |
| Open-source libraries and AI coding assistants | **Not stated.** Own code written during the hackathon, about 300 lines or more; a starter template with small changes fails |
| Repo | Public, with a `docker-compose.yml`; must show the app's main screen on its port with no keys and no `.env` |
| Video | YouTube, public or unlisted, 3 minutes or less, showing the product working |
| Deck | PDF, text is read. Four topics: problem and solution; who and how many; dependencies and what if they get costly or stop; launch plan. No page or size limit in the copied text |
| Live link | Optional, small bonus; not having one never counts against us |
| Judging weights | Not published |
| Submission | One per team, only once, by 30 Nov, 11:59 pm |

Still open (dashboard FAQ, not copied yet): real-time voice expectations, whether the video must show live voice, resubmission after a failed start, how long links must stay up.
