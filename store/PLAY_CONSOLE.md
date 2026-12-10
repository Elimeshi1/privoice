# Privoice: מה ממלאים ב-Play Console

כל מה שצריך להעלאה, לפי סדר המסכים ב-Play Console. הטקסטים בשפות נמצאים ב-`locales/`, צילומי המסך ב-`screenshots/`, הגרפיקה ב-`graphics/`.

## 1. יצירת האפליקציה
- **שם:** Privoice: Voice to Text
- **שפת ברירת מחדל:** English (United States) – en-US
- **סוג:** App · **חינם/בתשלום:** Free
- הצהרות: מאשרים מדיניות מפתחים וחוקי ייצוא ארה"ב.

## 2. Store listing (Main store listing)
- **App name / Short / Full description:** מתוך `locales/en-US.json` (`title`, `short`, `full`).
- **App icon:** `graphics/icon-512.png`
- **Feature graphic:** `graphics/feature-graphic.png`
- **Phone screenshots:** `screenshots/en-US/1.png` עד `4.png` (1080×1920)
- **תרגומים:** Store listing → Manage translations → Add your own translations → לכל שפה: הקבצים `locales/<קוד>.json` + `screenshots/<קוד>/`.
  הקודים בקבצים הם בדיוק הקודים של Play (iw-IL, zh-CN, no-NO וכו').
  אופציונלי: להעתיק את es-ES גם ל-es-419 ואת pt-BR גם ל-pt-PT.

## 3. Store settings
- **Category:** Tools (חלופה: Productivity)
- **Tags:** Transcription, Voice recorder, Productivity
- **Email:** support@elimeshi.top · **Website:** https://apps.elimeshi.top/privoice/
- **Phone:** לא חובה, להשאיר ריק.

## 4. App content (Policy → App content)

### Privacy policy
https://apps.elimeshi.top/privoice/privacy

### Ads
**No**, the app does not contain ads.

### App access
**All functionality is available without special access.** אין התחברות.

### Content rating (IARC)
- קטגוריה: **Utility, Productivity, Communication, or Other**
- כל השאלות (אלימות, מין, שפה, הימורים, סמים וכו'): **No**
- User interaction / sharing content with other users: **No** (השיתוף הוא דרך תפריט השיתוף של אנדרואיד, לא בתוך האפליקציה)
- Shares user location: **No** · Digital purchases: **No**
- צפוי: Everyone / PEGI 3.

### Target audience
- גילאים: **18 ומעלה** (אפשר גם 13+; לא לסמן מתחת ל-13, כדי לא להיכנס לדרישות Families).
- Appeals to children: **No**.

### Data safety
- Does your app collect or share any of the required user data types? **No**
  - האודיו והתמלולים מעובדים ונשמרים רק במכשיר. האפליקציה רק מורידה קבצי מודל מ-GitHub, בלי לשלוח מידע של המשתמש.
  - אין אנליטיקס, אין דיווח קריסות, אין פרסומות (נבדק: התלויות הן רק AndroidX/Compose/WorkManager).
- Is all user data encrypted in transit? **Yes** (ההורדות ב-HTTPS)
- Account creation: **My app does not allow users to create an account**
- Data deletion URL: לא נדרש (אין איסוף).

### Government apps / Financial features / Health / News
**No** לכולם.

### Foreground service permissions
האפליקציה מצהירה על שני סוגים. לכל אחד Play מבקש תיאור + קישור לסרטון (יוטיוב, אפשר Unlisted).

**Media processing** (`FOREGROUND_SERVICE_MEDIA_PROCESSING`, Android 15+)
> When the user shares an audio or video file to Privoice, the app decodes it and transcribes the speech on the device. This runs as a foreground service with a progress notification so it is not interrupted when the user returns to the app they shared from; long recordings can take a few minutes. The service stops as soon as the transcript is ready, and the result is shown in a notification.
- Impact if deferred or interrupted: The user would not receive the transcript they asked for; the work would be lost and must be restarted.

**Data sync** (`FOREGROUND_SERVICE_DATA_SYNC`)
> 1) Downloading a speech-recognition model (about 35 MB) the first time the user transcribes a recording in a new language, or when the user taps Download on the Languages screen. The transcription the user requested waits for this download. 2) On Android 14 and earlier, where the media-processing type does not exist, the same type is used for the user-initiated local transcription of a shared file (local file processing). Both are started by an explicit user action and stop when finished.
- Impact if deferred or interrupted: The requested transcription cannot start until the model is downloaded.

**קישור הסרטון לשני הסוגים:** https://www.youtube.com/watch?v=AiQXHlPJP0I

**איך נבנה הסרטון:** פותחים הודעה קולית באפליקציית הודעות → שתף → Privoice → רואים התראת "מוריד מודל" ואז "מתמלל" → מגיעה התראת התוצאה → לוחצים עליה ורואים את הטקסט. מקליטים עם מקליט המסך של הטלפון, במכשיר שעוד אין בו את המודל של השפה (או אחרי שמוחקים אותו במסך השפות).

## 5. Release
- Production → Create new release → להעלות את ה-AAB (`app/build/outputs/bundle/release/app-release.aab`).
- Play App Signing: לאשר (Google מחזיקה את מפתח החתימה, המפתח שלנו הוא מפתח העלאה).
- Countries: All countries.
- Release notes (en-US): `First release.`
- חשבון ארגוני חדש עובר ישר ל-Production, בלי 12 בודקים.

## לפני ההגשה
- [x] הריפו Elimeshi1/privoice ציבורי (10.12.2026).
- [ ] לבנות AAB חדש (`./gradlew bundleRelease`) עם תיקון סוגי ה-foreground service, ולהעלות את versionCode אם כבר הועלה AAB קודם.
- [x] סרטון ההסבר ביוטיוב (Unlisted): https://www.youtube.com/watch?v=AiQXHlPJP0I . לבנייה מחדש: `python3 store/video/video.py`.
- [x] elimeshi.top מאומת ב-Search Console (Domain property, דרך רשומת ה-TXT הקיימת; לא למחוק אותה).
