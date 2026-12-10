# Generates app/src/main/res/values*/strings.xml from the table below. Run: python3 tools/strings_gen.py
import os, html
KEYS = """app_name share_label ch_progress ch_result waiting decoding detecting loading_model downloading_model transcribing
result_title full_text_hint copy share failed unsupported_title unsupported_text needs_app_update no_speech copied
share_chooser no_audio_received no_read_permission transcribing_n transcribing_one no_audio_track model_load_failed download_failed untitled home_title
languages search_hint clear no_results empty_title empty_sub step1_title step1_sub step2_title step2_sub
step3_title step3_sub back delete delete_question cancel today_at yesterday_at langs_info installed_size
downloading_pct update_available download size_mb
timestamps share_as_text share_as_srt share_as_vtt""".split()

T = {}
T[""] = [  # English (default)
"Transcribe", "Transcribe", "Transcription progress", "Finished transcripts", "Waiting…", "Decoding audio", "Detecting language · %1$s", "Loading model · %1$s", "Downloading model · %1$s", "Transcribing · %1$s · %2$s",
"Transcript · %1$s", "(Tap to see the full text)", "Copy", "Share", "Transcription failed", "Language not supported", "%1$s isn't supported yet", "Requires a newer version of the app", "(No speech detected)", "Copied",
"Share transcript", "No audio file received", "Can't read this file", "Transcribing %1$d files…", "Transcribing…", "This file has no audio", "Couldn't load the model", "Model download failed (%1$d)", "Recording", "My transcripts",
"Languages", "Search transcripts", "Clear", "No results", "Share a recording, get text", "The language is detected automatically, and everything runs on your phone. Your recordings never leave it.", "Open a voice message or recording", "WhatsApp, Telegram, voice recorder, video files", "Tap Share and choose “Transcribe”", "You can share several files at once",
"The text arrives as a notification", "and is saved here to search and share", "Back", "Delete", "Delete this transcript?", "Cancel", "Today %1$s", "Yesterday %1$s", "The language of each recording is detected automatically. When a language isn't on your phone yet, its model (about 35 MB) downloads the first time it's needed. New languages added to the project appear here on their own.", "Installed · %1$s",
"Downloading… %1$d%%", "Update available", "Download", "%1$d MB"]

T["iw"] = [
"תמלול", "תמלל", "התקדמות תמלול", "תמלולים מוכנים", "ממתין…", "מפענח שמע", "מזהה שפה · %1$s", "טוען מודל · %1$s", "מוריד מודל · %1$s", "מתמלל · %1$s · %2$s",
"תמלול · %1$s", "(לחצו לטקסט המלא)", "העתק", "שתף", "התמלול נכשל", "שפה לא נתמכת", "%1$s עדיין לא נתמכת", "נדרשת גרסה חדשה יותר של האפליקציה", "(לא זוהה דיבור)", "הועתק",
"שתף תמלול", "לא התקבל קובץ שמע", "אין הרשאה לקרוא את הקובץ", "מתמלל %1$d קבצים…", "מתמלל…", "אין שמע בקובץ", "טעינת המודל נכשלה", "הורדת המודל נכשלה (%1$d)", "הקלטה", "התמלולים שלי",
"שפות", "חיפוש בתמלולים", "נקה", "לא נמצאו תוצאות", "שתפו הקלטה, קבלו טקסט", "השפה מזוהה אוטומטית, והכול רץ על הטלפון. ההקלטות לא יוצאות ממנו.", "פותחים הודעה קולית או הקלטה", "וואטסאפ, טלגרם, רשמקול, קבצי וידאו", "לוחצים שתף ובוחרים ״תמלל״", "אפשר גם כמה קבצים ביחד",
"הטקסט מגיע בהתראה", "ונשמר כאן לחיפוש ולשיתוף", "חזרה", "מחק", "למחוק את התמלול?", "ביטול", "היום %1$s", "אתמול %1$s", "השפה של כל הקלטה מזוהה אוטומטית. כששפה עוד לא נמצאת בטלפון, המודל שלה (כ-35 מ״ב) יורד בפעם הראשונה שצריך אותו. שפות חדשות שנוספות לפרויקט מופיעות כאן לבד.", "מותקן · %1$s",
"מוריד… %1$d%%", "יש עדכון", "הורד", "%1$d מ״ב"]

T["ar"] = [
"تفريغ صوتي", "تفريغ نصي", "تقدّم التفريغ", "النصوص الجاهزة", "في الانتظار…", "جارٍ فك ترميز الصوت", "جارٍ اكتشاف اللغة · %1$s", "جارٍ تحميل النموذج · %1$s", "جارٍ تنزيل النموذج · %1$s", "جارٍ التفريغ · %1$s · %2$s",
"النص · %1$s", "(اضغط لعرض النص الكامل)", "نسخ", "مشاركة", "فشل التفريغ", "اللغة غير مدعومة", "%1$s غير مدعومة بعد", "يتطلب إصدارًا أحدث من التطبيق", "(لم يُكتشف كلام)", "تم النسخ",
"مشاركة النص", "لم يُستلم ملف صوتي", "تعذّرت قراءة هذا الملف", "جارٍ تفريغ %1$d ملفات…", "جارٍ التفريغ…", "لا يحتوي هذا الملف على صوت", "تعذّر تحميل النموذج", "فشل تنزيل النموذج (%1$d)", "تسجيل", "نصوصي",
"اللغات", "البحث في النصوص", "مسح", "لا توجد نتائج", "شارك تسجيلًا واحصل على نص", "تُكتشف اللغة تلقائيًا، وكل شيء يعمل على هاتفك. لا تغادر تسجيلاتك الجهاز أبدًا.", "افتح رسالة صوتية أو تسجيلًا", "واتساب، تيليجرام، مسجّل الصوت، ملفات الفيديو", "اضغط مشاركة واختر «تفريغ نصي»", "يمكنك مشاركة عدة ملفات معًا",
"يصل النص في إشعار", "ويُحفظ هنا للبحث والمشاركة", "رجوع", "حذف", "حذف هذا النص؟", "إلغاء", "اليوم %1$s", "أمس %1$s", "تُكتشف لغة كل تسجيل تلقائيًا. عندما لا تكون اللغة على هاتفك بعد، يُنزَّل نموذجها (نحو 35 ميغابايت) في أول مرة تحتاجها. تظهر هنا تلقائيًا اللغات الجديدة التي تُضاف إلى المشروع.", "مثبّت · %1$s",
"جارٍ التنزيل… %1$d%%", "يتوفر تحديث", "تنزيل", "%1$d ميغابايت"]

T["es"] = [
"Transcribir", "Transcribir", "Progreso de la transcripción", "Transcripciones listas", "En espera…", "Decodificando audio", "Detectando idioma · %1$s", "Cargando modelo · %1$s", "Descargando modelo · %1$s", "Transcribiendo · %1$s · %2$s",
"Transcripción · %1$s", "(Toca para ver el texto completo)", "Copiar", "Compartir", "La transcripción falló", "Idioma no compatible", "%1$s aún no es compatible", "Requiere una versión más reciente de la app", "(No se detectó voz)", "Copiado",
"Compartir transcripción", "No se recibió ningún audio", "No se puede leer este archivo", "Transcribiendo %1$d archivos…", "Transcribiendo…", "Este archivo no tiene audio", "No se pudo cargar el modelo", "Error al descargar el modelo (%1$d)", "Grabación", "Mis transcripciones",
"Idiomas", "Buscar en transcripciones", "Borrar", "Sin resultados", "Comparte una grabación y obtén texto", "El idioma se detecta automáticamente y todo se procesa en tu teléfono. Tus grabaciones nunca salen de él.", "Abre un mensaje de voz o una grabación", "WhatsApp, Telegram, grabadora, archivos de vídeo", "Toca Compartir y elige «Transcribir»", "Puedes compartir varios archivos a la vez",
"El texto llega como notificación", "y se guarda aquí para buscarlo y compartirlo", "Atrás", "Eliminar", "¿Eliminar esta transcripción?", "Cancelar", "Hoy %1$s", "Ayer %1$s", "El idioma de cada grabación se detecta automáticamente. Si un idioma aún no está en tu teléfono, su modelo (unos 35 MB) se descarga la primera vez que se necesita. Los idiomas nuevos que se añadan al proyecto aparecerán aquí solos.", "Instalado · %1$s",
"Descargando… %1$d%%", "Actualización disponible", "Descargar", "%1$d MB"]

T["pt"] = [
"Transcrever", "Transcrever", "Progresso da transcrição", "Transcrições prontas", "Aguardando…", "Decodificando áudio", "Detectando idioma · %1$s", "Carregando modelo · %1$s", "Baixando modelo · %1$s", "Transcrevendo · %1$s · %2$s",
"Transcrição · %1$s", "(Toque para ver o texto completo)", "Copiar", "Compartilhar", "Falha na transcrição", "Idioma não suportado", "%1$s ainda não é suportado", "Requer uma versão mais recente do app", "(Nenhuma fala detectada)", "Copiado",
"Compartilhar transcrição", "Nenhum arquivo de áudio recebido", "Não é possível ler este arquivo", "Transcrevendo %1$d arquivos…", "Transcrevendo…", "Este arquivo não tem áudio", "Não foi possível carregar o modelo", "Falha ao baixar o modelo (%1$d)", "Gravação", "Minhas transcrições",
"Idiomas", "Pesquisar transcrições", "Limpar", "Nenhum resultado", "Compartilhe uma gravação, receba o texto", "O idioma é detectado automaticamente e tudo roda no seu celular. Suas gravações nunca saem dele.", "Abra uma mensagem de voz ou gravação", "WhatsApp, Telegram, gravador, arquivos de vídeo", "Toque em Compartilhar e escolha “Transcrever”", "Dá para compartilhar vários arquivos de uma vez",
"O texto chega como notificação", "e fica salvo aqui para pesquisar e compartilhar", "Voltar", "Excluir", "Excluir esta transcrição?", "Cancelar", "Hoje %1$s", "Ontem %1$s", "O idioma de cada gravação é detectado automaticamente. Quando um idioma ainda não está no celular, o modelo dele (cerca de 35 MB) é baixado na primeira vez que for necessário. Novos idiomas adicionados ao projeto aparecem aqui sozinhos.", "Instalado · %1$s",
"Baixando… %1$d%%", "Atualização disponível", "Baixar", "%1$d MB"]

T["fr"] = [
"Transcrire", "Transcrire", "Progression de la transcription", "Transcriptions terminées", "En attente…", "Décodage de l’audio", "Détection de la langue · %1$s", "Chargement du modèle · %1$s", "Téléchargement du modèle · %1$s", "Transcription · %1$s · %2$s",
"Transcription · %1$s", "(Touchez pour voir le texte complet)", "Copier", "Partager", "Échec de la transcription", "Langue non prise en charge", "%1$s n’est pas encore pris en charge", "Nécessite une version plus récente de l’application", "(Aucune parole détectée)", "Copié",
"Partager la transcription", "Aucun fichier audio reçu", "Impossible de lire ce fichier", "Transcription de %1$d fichiers…", "Transcription…", "Ce fichier ne contient pas d’audio", "Impossible de charger le modèle", "Échec du téléchargement du modèle (%1$d)", "Enregistrement", "Mes transcriptions",
"Langues", "Rechercher dans les transcriptions", "Effacer", "Aucun résultat", "Partagez un enregistrement, obtenez le texte", "La langue est détectée automatiquement et tout fonctionne sur votre téléphone. Vos enregistrements n’en sortent jamais.", "Ouvrez un message vocal ou un enregistrement", "WhatsApp, Telegram, dictaphone, fichiers vidéo", "Touchez Partager et choisissez « Transcrire »", "Vous pouvez partager plusieurs fichiers à la fois",
"Le texte arrive en notification", "et est enregistré ici pour le rechercher et le partager", "Retour", "Supprimer", "Supprimer cette transcription ?", "Annuler", "Aujourd’hui %1$s", "Hier %1$s", "La langue de chaque enregistrement est détectée automatiquement. Si une langue n’est pas encore sur votre téléphone, son modèle (environ 35 Mo) est téléchargé la première fois qu’il est nécessaire. Les nouvelles langues ajoutées au projet apparaissent ici d’elles-mêmes.", "Installé · %1$s",
"Téléchargement… %1$d%%", "Mise à jour disponible", "Télécharger", "%1$d Mo"]

T["de"] = [
"Transkribieren", "Transkribieren", "Fortschritt der Transkription", "Fertige Transkripte", "Warten…", "Audio wird dekodiert", "Sprache wird erkannt · %1$s", "Modell wird geladen · %1$s", "Modell wird heruntergeladen · %1$s", "Transkribiere · %1$s · %2$s",
"Transkript · %1$s", "(Tippen für den vollständigen Text)", "Kopieren", "Teilen", "Transkription fehlgeschlagen", "Sprache nicht unterstützt", "%1$s wird noch nicht unterstützt", "Erfordert eine neuere App-Version", "(Keine Sprache erkannt)", "Kopiert",
"Transkript teilen", "Keine Audiodatei empfangen", "Diese Datei kann nicht gelesen werden", "%1$d Dateien werden transkribiert…", "Wird transkribiert…", "Diese Datei enthält kein Audio", "Modell konnte nicht geladen werden", "Download des Modells fehlgeschlagen (%1$d)", "Aufnahme", "Meine Transkripte",
"Sprachen", "Transkripte durchsuchen", "Löschen", "Keine Ergebnisse", "Aufnahme teilen, Text erhalten", "Die Sprache wird automatisch erkannt, und alles läuft auf deinem Handy. Deine Aufnahmen verlassen es nie.", "Öffne eine Sprachnachricht oder Aufnahme", "WhatsApp, Telegram, Sprachrekorder, Videodateien", "Tippe auf Teilen und wähle „Transkribieren“", "Du kannst mehrere Dateien auf einmal teilen",
"Der Text kommt als Benachrichtigung", "und wird hier zum Suchen und Teilen gespeichert", "Zurück", "Löschen", "Dieses Transkript löschen?", "Abbrechen", "Heute %1$s", "Gestern %1$s", "Die Sprache jeder Aufnahme wird automatisch erkannt. Ist eine Sprache noch nicht auf deinem Handy, wird ihr Modell (ca. 35 MB) beim ersten Bedarf heruntergeladen. Neue Sprachen, die dem Projekt hinzugefügt werden, erscheinen hier von selbst.", "Installiert · %1$s",
"Wird heruntergeladen… %1$d%%", "Update verfügbar", "Herunterladen", "%1$d MB"]

T["it"] = [
"Trascrivi", "Trascrivi", "Avanzamento trascrizione", "Trascrizioni pronte", "In attesa…", "Decodifica dell’audio", "Rilevamento lingua · %1$s", "Caricamento modello · %1$s", "Download modello · %1$s", "Trascrizione · %1$s · %2$s",
"Trascrizione · %1$s", "(Tocca per il testo completo)", "Copia", "Condividi", "Trascrizione non riuscita", "Lingua non supportata", "%1$s non è ancora supportato", "Richiede una versione più recente dell’app", "(Nessun parlato rilevato)", "Copiato",
"Condividi trascrizione", "Nessun file audio ricevuto", "Impossibile leggere questo file", "Trascrizione di %1$d file…", "Trascrizione…", "Questo file non contiene audio", "Impossibile caricare il modello", "Download del modello non riuscito (%1$d)", "Registrazione", "Le mie trascrizioni",
"Lingue", "Cerca nelle trascrizioni", "Cancella", "Nessun risultato", "Condividi una registrazione, ottieni il testo", "La lingua viene rilevata automaticamente e tutto funziona sul telefono. Le tue registrazioni non lo lasciano mai.", "Apri un messaggio vocale o una registrazione", "WhatsApp, Telegram, registratore, file video", "Tocca Condividi e scegli “Trascrivi”", "Puoi condividere più file insieme",
"Il testo arriva come notifica", "e viene salvato qui per cercarlo e condividerlo", "Indietro", "Elimina", "Eliminare questa trascrizione?", "Annulla", "Oggi %1$s", "Ieri %1$s", "La lingua di ogni registrazione viene rilevata automaticamente. Se una lingua non è ancora sul telefono, il suo modello (circa 35 MB) viene scaricato la prima volta che serve. Le nuove lingue aggiunte al progetto compaiono qui da sole.", "Installato · %1$s",
"Download… %1$d%%", "Aggiornamento disponibile", "Scarica", "%1$d MB"]

T["ru"] = [
"Расшифровка", "Расшифровать", "Ход расшифровки", "Готовые расшифровки", "Ожидание…", "Декодирование аудио", "Определение языка · %1$s", "Загрузка модели · %1$s", "Скачивание модели · %1$s", "Расшифровка · %1$s · %2$s",
"Расшифровка · %1$s", "(Нажмите, чтобы открыть весь текст)", "Копировать", "Поделиться", "Не удалось расшифровать", "Язык не поддерживается", "%1$s пока не поддерживается", "Нужна более новая версия приложения", "(Речь не обнаружена)", "Скопировано",
"Поделиться расшифровкой", "Аудиофайл не получен", "Не удаётся прочитать файл", "Расшифровка файлов: %1$d…", "Расшифровка…", "В файле нет звука", "Не удалось загрузить модель", "Не удалось скачать модель (%1$d)", "Запись", "Мои расшифровки",
"Языки", "Поиск по расшифровкам", "Очистить", "Ничего не найдено", "Поделитесь записью — получите текст", "Язык определяется автоматически, всё работает на телефоне. Записи никуда не отправляются.", "Откройте голосовое сообщение или запись", "WhatsApp, Telegram, диктофон, видеофайлы", "Нажмите «Поделиться» и выберите «Расшифровать»", "Можно отправить сразу несколько файлов",
"Текст придёт в уведомлении", "и сохранится здесь для поиска и отправки", "Назад", "Удалить", "Удалить эту расшифровку?", "Отмена", "Сегодня %1$s", "Вчера %1$s", "Язык каждой записи определяется автоматически. Если языка ещё нет на телефоне, его модель (около 35 МБ) скачается при первой необходимости. Новые языки, добавленные в проект, появятся здесь сами.", "Установлено · %1$s",
"Скачивание… %1$d%%", "Доступно обновление", "Скачать", "%1$d МБ"]

T["uk"] = [
"Розшифровка", "Розшифрувати", "Хід розшифровки", "Готові розшифровки", "Очікування…", "Декодування аудіо", "Визначення мови · %1$s", "Завантаження моделі · %1$s", "Завантаження моделі з мережі · %1$s", "Розшифровка · %1$s · %2$s",
"Розшифровка · %1$s", "(Натисніть, щоб відкрити весь текст)", "Копіювати", "Поділитися", "Не вдалося розшифрувати", "Мова не підтримується", "%1$s поки не підтримується", "Потрібна новіша версія застосунку", "(Мовлення не виявлено)", "Скопійовано",
"Поділитися розшифровкою", "Аудіофайл не отримано", "Не вдається прочитати файл", "Розшифровка файлів: %1$d…", "Розшифровка…", "У файлі немає звуку", "Не вдалося завантажити модель", "Не вдалося завантажити модель (%1$d)", "Запис", "Мої розшифровки",
"Мови", "Пошук у розшифровках", "Очистити", "Нічого не знайдено", "Поділіться записом — отримайте текст", "Мова визначається автоматично, усе працює на телефоні. Записи нікуди не надсилаються.", "Відкрийте голосове повідомлення або запис", "WhatsApp, Telegram, диктофон, відеофайли", "Натисніть «Поділитися» й виберіть «Розшифрувати»", "Можна надіслати кілька файлів одразу",
"Текст надійде у сповіщенні", "і збережеться тут для пошуку й надсилання", "Назад", "Видалити", "Видалити цю розшифровку?", "Скасувати", "Сьогодні %1$s", "Учора %1$s", "Мова кожного запису визначається автоматично. Якщо мови ще немає на телефоні, її модель (близько 35 МБ) завантажиться під час першої потреби. Нові мови, додані до проєкту, з’являться тут самі.", "Встановлено · %1$s",
"Завантаження… %1$d%%", "Є оновлення", "Завантажити", "%1$d МБ"]

T["tr"] = [
"Yazıya Dök", "Yazıya dök", "Dökümün ilerlemesi", "Hazır dökümler", "Bekleniyor…", "Ses çözülüyor", "Dil algılanıyor · %1$s", "Model yükleniyor · %1$s", "Model indiriliyor · %1$s", "Yazıya dökülüyor · %1$s · %2$s",
"Döküm · %1$s", "(Metnin tamamı için dokunun)", "Kopyala", "Paylaş", "Yazıya dökme başarısız", "Dil desteklenmiyor", "%1$s henüz desteklenmiyor", "Uygulamanın daha yeni bir sürümü gerekiyor", "(Konuşma algılanmadı)", "Kopyalandı",
"Dökümü paylaş", "Ses dosyası alınmadı", "Bu dosya okunamıyor", "%1$d dosya yazıya dökülüyor…", "Yazıya dökülüyor…", "Bu dosyada ses yok", "Model yüklenemedi", "Model indirilemedi (%1$d)", "Kayıt", "Dökümlerim",
"Diller", "Dökümlerde ara", "Temizle", "Sonuç yok", "Bir kaydı paylaşın, metni alın", "Dil otomatik algılanır ve her şey telefonunuzda çalışır. Kayıtlarınız telefondan hiç çıkmaz.", "Bir sesli mesaj veya kayıt açın", "WhatsApp, Telegram, ses kaydedici, video dosyaları", "Paylaş'a dokunup “Yazıya dök”ü seçin", "Birden fazla dosyayı aynı anda paylaşabilirsiniz",
"Metin bildirim olarak gelir", "ve aramak ve paylaşmak için burada saklanır", "Geri", "Sil", "Bu döküm silinsin mi?", "İptal", "Bugün %1$s", "Dün %1$s", "Her kaydın dili otomatik algılanır. Bir dil henüz telefonunuzda yoksa, modeli (yaklaşık 35 MB) ilk gerektiğinde indirilir. Projeye eklenen yeni diller burada kendiliğinden görünür.", "Yüklü · %1$s",
"İndiriliyor… %%%1$d", "Güncelleme var", "İndir", "%1$d MB"]

T["pl"] = [
"Transkrypcja", "Transkrybuj", "Postęp transkrypcji", "Gotowe transkrypcje", "Oczekiwanie…", "Dekodowanie dźwięku", "Wykrywanie języka · %1$s", "Wczytywanie modelu · %1$s", "Pobieranie modelu · %1$s", "Transkrypcja · %1$s · %2$s",
"Transkrypcja · %1$s", "(Dotknij, aby zobaczyć cały tekst)", "Kopiuj", "Udostępnij", "Transkrypcja nie powiodła się", "Język nieobsługiwany", "%1$s nie jest jeszcze obsługiwany", "Wymaga nowszej wersji aplikacji", "(Nie wykryto mowy)", "Skopiowano",
"Udostępnij transkrypcję", "Nie otrzymano pliku audio", "Nie można odczytać tego pliku", "Transkrypcja plików: %1$d…", "Transkrypcja…", "Ten plik nie zawiera dźwięku", "Nie udało się wczytać modelu", "Nie udało się pobrać modelu (%1$d)", "Nagranie", "Moje transkrypcje",
"Języki", "Szukaj w transkrypcjach", "Wyczyść", "Brak wyników", "Udostępnij nagranie, otrzymaj tekst", "Język jest wykrywany automatycznie, a wszystko działa na telefonie. Twoje nagrania nigdy go nie opuszczają.", "Otwórz wiadomość głosową lub nagranie", "WhatsApp, Telegram, dyktafon, pliki wideo", "Dotknij Udostępnij i wybierz „Transkrybuj”", "Możesz udostępnić kilka plików naraz",
"Tekst przychodzi w powiadomieniu", "i zostaje zapisany tutaj do wyszukiwania i udostępniania", "Wstecz", "Usuń", "Usunąć tę transkrypcję?", "Anuluj", "Dziś %1$s", "Wczoraj %1$s", "Język każdego nagrania jest wykrywany automatycznie. Jeśli języka nie ma jeszcze na telefonie, jego model (ok. 35 MB) pobierze się przy pierwszej potrzebie. Nowe języki dodane do projektu pojawią się tu same.", "Zainstalowano · %1$s",
"Pobieranie… %1$d%%", "Dostępna aktualizacja", "Pobierz", "%1$d MB"]

T["nl"] = [
"Transcriberen", "Transcriberen", "Voortgang transcriptie", "Klaar transcripties", "Wachten…", "Audio decoderen", "Taal herkennen · %1$s", "Model laden · %1$s", "Model downloaden · %1$s", "Transcriberen · %1$s · %2$s",
"Transcriptie · %1$s", "(Tik voor de volledige tekst)", "Kopiëren", "Delen", "Transcriptie mislukt", "Taal niet ondersteund", "%1$s wordt nog niet ondersteund", "Vereist een nieuwere versie van de app", "(Geen spraak gedetecteerd)", "Gekopieerd",
"Transcriptie delen", "Geen audiobestand ontvangen", "Kan dit bestand niet lezen", "%1$d bestanden transcriberen…", "Transcriberen…", "Dit bestand bevat geen audio", "Kan het model niet laden", "Model downloaden mislukt (%1$d)", "Opname", "Mijn transcripties",
"Talen", "Zoeken in transcripties", "Wissen", "Geen resultaten", "Deel een opname, krijg tekst", "De taal wordt automatisch herkend en alles draait op je telefoon. Je opnames verlaten hem nooit.", "Open een spraakbericht of opname", "WhatsApp, Telegram, recorder, videobestanden", "Tik op Delen en kies ‘Transcriberen’", "Je kunt meerdere bestanden tegelijk delen",
"De tekst komt als melding", "en wordt hier bewaard om te zoeken en te delen", "Terug", "Verwijderen", "Deze transcriptie verwijderen?", "Annuleren", "Vandaag %1$s", "Gisteren %1$s", "De taal van elke opname wordt automatisch herkend. Staat een taal nog niet op je telefoon, dan wordt het model (ca. 35 MB) gedownload zodra het nodig is. Nieuwe talen die aan het project worden toegevoegd, verschijnen hier vanzelf.", "Geïnstalleerd · %1$s",
"Downloaden… %1$d%%", "Update beschikbaar", "Downloaden", "%1$d MB"]

T["ja"] = [
"文字起こし", "文字起こし", "文字起こしの進行状況", "完了した文字起こし", "待機中…", "音声をデコード中", "言語を判定中 · %1$s", "モデルを読み込み中 · %1$s", "モデルをダウンロード中 · %1$s", "文字起こし中 · %1$s · %2$s",
"文字起こし · %1$s", "（タップして全文を表示）", "コピー", "共有", "文字起こしに失敗しました", "未対応の言語", "%1$sにはまだ対応していません", "新しいバージョンのアプリが必要です", "（音声が検出されませんでした）", "コピーしました",
"文字起こしを共有", "音声ファイルを受け取れませんでした", "このファイルを読み取れません", "%1$d 件のファイルを文字起こし中…", "文字起こし中…", "このファイルには音声がありません", "モデルを読み込めませんでした", "モデルのダウンロードに失敗しました（%1$d）", "録音", "マイ文字起こし",
"言語", "文字起こしを検索", "クリア", "結果がありません", "録音を共有してテキストに", "言語は自動で判定され、処理はすべてスマートフォン上で行われます。録音が外部に送られることはありません。", "ボイスメッセージや録音を開く", "WhatsApp、Telegram、ボイスレコーダー、動画ファイル", "共有をタップして「文字起こし」を選ぶ", "複数のファイルをまとめて共有できます",
"テキストが通知で届きます", "ここに保存され、検索や共有ができます", "戻る", "削除", "この文字起こしを削除しますか？", "キャンセル", "今日 %1$s", "昨日 %1$s", "録音ごとに言語が自動で判定されます。まだ端末にない言語は、初めて必要になったときにモデル（約 35 MB）がダウンロードされます。プロジェクトに追加された新しい言語は自動的にここに表示されます。", "インストール済み · %1$s",
"ダウンロード中… %1$d%%", "アップデートあり", "ダウンロード", "%1$d MB"]

T["ko"] = [
"받아쓰기", "받아쓰기", "받아쓰기 진행 상황", "완료된 받아쓰기", "대기 중…", "오디오 디코딩 중", "언어 감지 중 · %1$s", "모델 불러오는 중 · %1$s", "모델 다운로드 중 · %1$s", "받아쓰는 중 · %1$s · %2$s",
"받아쓰기 · %1$s", "(탭하여 전체 텍스트 보기)", "복사", "공유", "받아쓰기 실패", "지원되지 않는 언어", "%1$s은(는) 아직 지원되지 않습니다", "최신 버전의 앱이 필요합니다", "(음성이 감지되지 않음)", "복사됨",
"받아쓰기 공유", "오디오 파일을 받지 못했습니다", "이 파일을 읽을 수 없습니다", "파일 %1$d개 받아쓰는 중…", "받아쓰는 중…", "이 파일에는 오디오가 없습니다", "모델을 불러올 수 없습니다", "모델 다운로드 실패 (%1$d)", "녹음", "내 받아쓰기",
"언어", "받아쓰기 검색", "지우기", "결과 없음", "녹음을 공유하면 텍스트로", "언어는 자동으로 감지되며 모든 처리는 휴대전화에서 이루어집니다. 녹음은 기기 밖으로 나가지 않습니다.", "음성 메시지나 녹음을 엽니다", "WhatsApp, Telegram, 녹음기, 동영상 파일", "공유를 누르고 ‘받아쓰기’를 선택합니다", "여러 파일을 한 번에 공유할 수 있습니다",
"텍스트가 알림으로 도착합니다", "여기에 저장되어 검색하고 공유할 수 있습니다", "뒤로", "삭제", "이 받아쓰기를 삭제할까요?", "취소", "오늘 %1$s", "어제 %1$s", "녹음마다 언어가 자동으로 감지됩니다. 아직 휴대전화에 없는 언어는 처음 필요할 때 모델(약 35MB)이 다운로드됩니다. 프로젝트에 새로 추가된 언어는 여기에 자동으로 표시됩니다.", "설치됨 · %1$s",
"다운로드 중… %1$d%%", "업데이트 있음", "다운로드", "%1$dMB"]

T["zh-rCN"] = [
"语音转文字", "转文字", "转写进度", "已完成的转写", "等待中…", "正在解码音频", "正在识别语言 · %1$s", "正在加载模型 · %1$s", "正在下载模型 · %1$s", "正在转写 · %1$s · %2$s",
"转写 · %1$s", "（点按查看全文）", "复制", "分享", "转写失败", "不支持该语言", "暂不支持%1$s", "需要更新版本的应用", "（未检测到语音）", "已复制",
"分享转写", "未收到音频文件", "无法读取此文件", "正在转写 %1$d 个文件…", "正在转写…", "此文件没有音频", "无法加载模型", "模型下载失败（%1$d）", "录音", "我的转写",
"语言", "搜索转写", "清除", "无结果", "分享录音，获得文字", "自动识别语言，全部在手机上处理。您的录音不会离开手机。", "打开语音消息或录音", "WhatsApp、Telegram、录音机、视频文件", "点按分享并选择“转文字”", "可以一次分享多个文件",
"文字通过通知送达", "并保存在这里，方便搜索和分享", "返回", "删除", "要删除这条转写吗？", "取消", "今天 %1$s", "昨天 %1$s", "每段录音的语言都会自动识别。如果手机上还没有某种语言，首次需要时会下载其模型（约 35 MB）。项目新增的语言会自动出现在这里。", "已安装 · %1$s",
"正在下载… %1$d%%", "有更新", "下载", "%1$d MB"]

T["zh-rTW"] = [
"語音轉文字", "轉文字", "轉寫進度", "已完成的轉寫", "等待中…", "正在解碼音訊", "正在辨識語言 · %1$s", "正在載入模型 · %1$s", "正在下載模型 · %1$s", "正在轉寫 · %1$s · %2$s",
"轉寫 · %1$s", "（輕觸查看全文）", "複製", "分享", "轉寫失敗", "不支援此語言", "尚不支援%1$s", "需要較新版本的應用程式", "（未偵測到語音）", "已複製",
"分享轉寫", "未收到音訊檔", "無法讀取此檔案", "正在轉寫 %1$d 個檔案…", "正在轉寫…", "此檔案沒有音訊", "無法載入模型", "模型下載失敗（%1$d）", "錄音", "我的轉寫",
"語言", "搜尋轉寫", "清除", "沒有結果", "分享錄音，取得文字", "自動辨識語言，全部在手機上處理。您的錄音不會離開手機。", "開啟語音訊息或錄音", "WhatsApp、Telegram、錄音程式、影片檔", "輕觸分享並選擇「轉文字」", "可以一次分享多個檔案",
"文字會以通知送達", "並儲存在這裡，方便搜尋和分享", "返回", "刪除", "要刪除這則轉寫嗎？", "取消", "今天 %1$s", "昨天 %1$s", "每段錄音的語言都會自動辨識。如果手機上還沒有某種語言，第一次需要時會下載它的模型（約 35 MB）。專案新增的語言會自動出現在這裡。", "已安裝 · %1$s",
"正在下載… %1$d%%", "有更新", "下載", "%1$d MB"]

T["hi"] = [
"ट्रांसक्राइब", "ट्रांसक्राइब करें", "ट्रांसक्रिप्शन की प्रगति", "तैयार ट्रांसक्रिप्ट", "प्रतीक्षा…", "ऑडियो डिकोड हो रहा है", "भाषा पहचानी जा रही है · %1$s", "मॉडल लोड हो रहा है · %1$s", "मॉडल डाउनलोड हो रहा है · %1$s", "ट्रांसक्राइब हो रहा है · %1$s · %2$s",
"ट्रांसक्रिप्ट · %1$s", "(पूरा टेक्स्ट देखने के लिए टैप करें)", "कॉपी करें", "शेयर करें", "ट्रांसक्रिप्शन विफल रहा", "भाषा समर्थित नहीं है", "%1$s अभी समर्थित नहीं है", "ऐप का नया संस्करण चाहिए", "(कोई आवाज़ नहीं मिली)", "कॉपी हो गया",
"ट्रांसक्रिप्ट शेयर करें", "कोई ऑडियो फ़ाइल नहीं मिली", "यह फ़ाइल पढ़ी नहीं जा सकती", "%1$d फ़ाइलें ट्रांसक्राइब हो रही हैं…", "ट्रांसक्राइब हो रहा है…", "इस फ़ाइल में ऑडियो नहीं है", "मॉडल लोड नहीं हो सका", "मॉडल डाउनलोड विफल (%1$d)", "रिकॉर्डिंग", "मेरे ट्रांसक्रिप्ट",
"भाषाएँ", "ट्रांसक्रिप्ट में खोजें", "साफ़ करें", "कोई परिणाम नहीं", "रिकॉर्डिंग शेयर करें, टेक्स्ट पाएँ", "भाषा अपने-आप पहचानी जाती है और सब कुछ आपके फ़ोन पर चलता है। आपकी रिकॉर्डिंग कभी फ़ोन से बाहर नहीं जाती।", "कोई वॉइस मैसेज या रिकॉर्डिंग खोलें", "WhatsApp, Telegram, वॉइस रिकॉर्डर, वीडियो फ़ाइलें", "शेयर पर टैप करें और “ट्रांसक्राइब करें” चुनें", "एक साथ कई फ़ाइलें शेयर कर सकते हैं",
"टेक्स्ट सूचना के रूप में आता है", "और खोजने व शेयर करने के लिए यहाँ सहेजा जाता है", "वापस", "हटाएँ", "यह ट्रांसक्रिप्ट हटाएँ?", "रद्द करें", "आज %1$s", "कल %1$s", "हर रिकॉर्डिंग की भाषा अपने-आप पहचानी जाती है। जो भाषा अभी फ़ोन पर नहीं है, उसका मॉडल (लगभग 35 MB) पहली बार ज़रूरत पड़ने पर डाउनलोड होता है। प्रोजेक्ट में जोड़ी गई नई भाषाएँ यहाँ अपने-आप दिखेंगी।", "इंस्टॉल है · %1$s",
"डाउनलोड हो रहा है… %1$d%%", "अपडेट उपलब्ध", "डाउनलोड करें", "%1$d MB"]

T["in"] = [
"Transkripsi", "Transkripsikan", "Progres transkripsi", "Transkrip selesai", "Menunggu…", "Mendekode audio", "Mendeteksi bahasa · %1$s", "Memuat model · %1$s", "Mengunduh model · %1$s", "Mentranskripsi · %1$s · %2$s",
"Transkrip · %1$s", "(Ketuk untuk melihat teks lengkap)", "Salin", "Bagikan", "Transkripsi gagal", "Bahasa tidak didukung", "%1$s belum didukung", "Memerlukan versi aplikasi yang lebih baru", "(Tidak ada suara terdeteksi)", "Disalin",
"Bagikan transkrip", "Tidak ada file audio yang diterima", "Tidak dapat membaca file ini", "Mentranskripsi %1$d file…", "Mentranskripsi…", "File ini tidak berisi audio", "Tidak dapat memuat model", "Gagal mengunduh model (%1$d)", "Rekaman", "Transkrip saya",
"Bahasa", "Cari transkrip", "Hapus teks", "Tidak ada hasil", "Bagikan rekaman, dapatkan teks", "Bahasa terdeteksi otomatis dan semuanya berjalan di ponsel Anda. Rekaman tidak pernah keluar dari ponsel.", "Buka pesan suara atau rekaman", "WhatsApp, Telegram, perekam suara, file video", "Ketuk Bagikan lalu pilih “Transkripsikan”", "Anda bisa membagikan beberapa file sekaligus",
"Teks dikirim sebagai notifikasi", "dan disimpan di sini untuk dicari dan dibagikan", "Kembali", "Hapus", "Hapus transkrip ini?", "Batal", "Hari ini %1$s", "Kemarin %1$s", "Bahasa setiap rekaman terdeteksi otomatis. Jika bahasa belum ada di ponsel, modelnya (sekitar 35 MB) diunduh saat pertama kali dibutuhkan. Bahasa baru yang ditambahkan ke proyek akan muncul di sini dengan sendirinya.", "Terpasang · %1$s",
"Mengunduh… %1$d%%", "Pembaruan tersedia", "Unduh", "%1$d MB"]

T["ms"] = [
"Transkripsi", "Transkripsikan", "Kemajuan transkripsi", "Transkrip siap", "Menunggu…", "Menyahkod audio", "Mengesan bahasa · %1$s", "Memuatkan model · %1$s", "Memuat turun model · %1$s", "Mentranskripsi · %1$s · %2$s",
"Transkrip · %1$s", "(Ketik untuk melihat teks penuh)", "Salin", "Kongsi", "Transkripsi gagal", "Bahasa tidak disokong", "%1$s belum disokong", "Memerlukan versi apl yang lebih baharu", "(Tiada pertuturan dikesan)", "Disalin",
"Kongsi transkrip", "Tiada fail audio diterima", "Tidak dapat membaca fail ini", "Mentranskripsi %1$d fail…", "Mentranskripsi…", "Fail ini tiada audio", "Tidak dapat memuatkan model", "Gagal memuat turun model (%1$d)", "Rakaman", "Transkrip saya",
"Bahasa", "Cari transkrip", "Kosongkan", "Tiada hasil", "Kongsi rakaman, dapatkan teks", "Bahasa dikesan secara automatik dan semuanya berjalan pada telefon anda. Rakaman anda tidak pernah keluar daripadanya.", "Buka mesej suara atau rakaman", "WhatsApp, Telegram, perakam suara, fail video", "Ketik Kongsi dan pilih “Transkripsikan”", "Anda boleh berkongsi beberapa fail sekali gus",
"Teks tiba sebagai pemberitahuan", "dan disimpan di sini untuk dicari dan dikongsi", "Kembali", "Padam", "Padam transkrip ini?", "Batal", "Hari ini %1$s", "Semalam %1$s", "Bahasa setiap rakaman dikesan secara automatik. Jika sesuatu bahasa belum ada pada telefon, modelnya (kira-kira 35 MB) dimuat turun kali pertama ia diperlukan. Bahasa baharu yang ditambah pada projek akan muncul di sini dengan sendirinya.", "Dipasang · %1$s",
"Memuat turun… %1$d%%", "Kemas kini tersedia", "Muat turun", "%1$d MB"]

T["vi"] = [
"Chép lời", "Chép lời", "Tiến độ chép lời", "Bản chép lời đã xong", "Đang chờ…", "Đang giải mã âm thanh", "Đang nhận diện ngôn ngữ · %1$s", "Đang tải mô hình · %1$s", "Đang tải xuống mô hình · %1$s", "Đang chép lời · %1$s · %2$s",
"Bản chép lời · %1$s", "(Nhấn để xem toàn bộ văn bản)", "Sao chép", "Chia sẻ", "Chép lời thất bại", "Ngôn ngữ chưa được hỗ trợ", "%1$s chưa được hỗ trợ", "Cần phiên bản ứng dụng mới hơn", "(Không phát hiện giọng nói)", "Đã sao chép",
"Chia sẻ bản chép lời", "Không nhận được tệp âm thanh", "Không thể đọc tệp này", "Đang chép lời %1$d tệp…", "Đang chép lời…", "Tệp này không có âm thanh", "Không thể tải mô hình", "Tải mô hình thất bại (%1$d)", "Bản ghi âm", "Bản chép lời của tôi",
"Ngôn ngữ", "Tìm trong bản chép lời", "Xóa", "Không có kết quả", "Chia sẻ bản ghi âm, nhận văn bản", "Ngôn ngữ được nhận diện tự động và mọi thứ chạy trên điện thoại. Bản ghi âm của bạn không bao giờ rời khỏi máy.", "Mở tin nhắn thoại hoặc bản ghi âm", "WhatsApp, Telegram, máy ghi âm, tệp video", "Nhấn Chia sẻ và chọn “Chép lời”", "Có thể chia sẻ nhiều tệp cùng lúc",
"Văn bản đến dưới dạng thông báo", "và được lưu ở đây để tìm kiếm và chia sẻ", "Quay lại", "Xóa", "Xóa bản chép lời này?", "Hủy", "Hôm nay %1$s", "Hôm qua %1$s", "Ngôn ngữ của mỗi bản ghi được nhận diện tự động. Nếu điện thoại chưa có một ngôn ngữ, mô hình của nó (khoảng 35 MB) sẽ được tải xuống ở lần đầu cần dùng. Ngôn ngữ mới được thêm vào dự án sẽ tự xuất hiện ở đây.", "Đã cài · %1$s",
"Đang tải xuống… %1$d%%", "Có bản cập nhật", "Tải xuống", "%1$d MB"]

T["fa"] = [
"رونویسی", "رونویسی", "پیشرفت رونویسی", "رونویسی‌های آماده", "در انتظار…", "رمزگشایی صدا", "تشخیص زبان · %1$s", "بارگیری مدل · %1$s", "دانلود مدل · %1$s", "در حال رونویسی · %1$s · %2$s",
"رونویسی · %1$s", "(برای دیدن متن کامل ضربه بزنید)", "کپی", "اشتراک‌گذاری", "رونویسی ناموفق بود", "زبان پشتیبانی نمی‌شود", "%1$s هنوز پشتیبانی نمی‌شود", "به نسخهٔ جدیدتر برنامه نیاز است", "(گفتاری تشخیص داده نشد)", "کپی شد",
"اشتراک‌گذاری رونویسی", "فایل صوتی دریافت نشد", "خواندن این فایل ممکن نیست", "در حال رونویسی %1$d فایل…", "در حال رونویسی…", "این فایل صدا ندارد", "بارگیری مدل ناموفق بود", "دانلود مدل ناموفق بود (%1$d)", "ضبط", "رونویسی‌های من",
"زبان‌ها", "جستجو در رونویسی‌ها", "پاک کردن", "نتیجه‌ای نیست", "ضبط را به اشتراک بگذارید، متن بگیرید", "زبان به‌طور خودکار تشخیص داده می‌شود و همه‌چیز روی گوشی شما اجرا می‌شود. ضبط‌های شما هرگز از گوشی خارج نمی‌شوند.", "یک پیام صوتی یا ضبط را باز کنید", "واتس‌اپ، تلگرام، ضبط صدا، فایل‌های ویدیویی", "روی اشتراک‌گذاری بزنید و «رونویسی» را انتخاب کنید", "می‌توانید چند فایل را با هم بفرستید",
"متن به‌صورت اعلان می‌رسد", "و برای جستجو و اشتراک‌گذاری اینجا ذخیره می‌شود", "بازگشت", "حذف", "این رونویسی حذف شود؟", "لغو", "امروز %1$s", "دیروز %1$s", "زبان هر ضبط به‌طور خودکار تشخیص داده می‌شود. اگر زبانی هنوز روی گوشی نباشد، مدل آن (حدود ۳۵ مگابایت) اولین بار که لازم شود دانلود می‌شود. زبان‌های تازه‌ای که به پروژه اضافه می‌شوند خودبه‌خود اینجا نمایش داده می‌شوند.", "نصب‌شده · %1$s",
"در حال دانلود… %1$d%%", "به‌روزرسانی موجود است", "دانلود", "%1$d مگابایت"]

T["cs"] = [
"Přepis", "Přepsat", "Průběh přepisu", "Hotové přepisy", "Čekání…", "Dekódování zvuku", "Rozpoznávání jazyka · %1$s", "Načítání modelu · %1$s", "Stahování modelu · %1$s", "Přepisování · %1$s · %2$s",
"Přepis · %1$s", "(Klepnutím zobrazíte celý text)", "Kopírovat", "Sdílet", "Přepis se nezdařil", "Jazyk není podporován", "%1$s zatím není podporována", "Vyžaduje novější verzi aplikace", "(Nebyla rozpoznána řeč)", "Zkopírováno",
"Sdílet přepis", "Nebyl přijat žádný zvukový soubor", "Tento soubor nelze přečíst", "Přepisování souborů: %1$d…", "Přepisování…", "Tento soubor neobsahuje zvuk", "Model se nepodařilo načíst", "Stažení modelu se nezdařilo (%1$d)", "Nahrávka", "Moje přepisy",
"Jazyky", "Hledat v přepisech", "Vymazat", "Žádné výsledky", "Sdílejte nahrávku, získejte text", "Jazyk se rozpozná automaticky a vše běží ve vašem telefonu. Nahrávky ho nikdy neopustí.", "Otevřete hlasovou zprávu nebo nahrávku", "WhatsApp, Telegram, diktafon, videosoubory", "Klepněte na Sdílet a zvolte „Přepsat“", "Můžete sdílet několik souborů najednou",
"Text přijde jako oznámení", "a uloží se sem k vyhledávání a sdílení", "Zpět", "Smazat", "Smazat tento přepis?", "Zrušit", "Dnes %1$s", "Včera %1$s", "Jazyk každé nahrávky se rozpozná automaticky. Pokud jazyk ještě v telefonu není, jeho model (asi 35 MB) se stáhne, když je poprvé potřeba. Nové jazyky přidané do projektu se tu objeví samy.", "Nainstalováno · %1$s",
"Stahování… %1$d %%", "K dispozici je aktualizace", "Stáhnout", "%1$d MB"]

T["sv"] = [
"Transkribera", "Transkribera", "Transkriberingsförlopp", "Färdiga transkriptioner", "Väntar…", "Avkodar ljud", "Identifierar språk · %1$s", "Läser in modell · %1$s", "Laddar ned modell · %1$s", "Transkriberar · %1$s · %2$s",
"Transkription · %1$s", "(Tryck för att se hela texten)", "Kopiera", "Dela", "Transkriberingen misslyckades", "Språket stöds inte", "%1$s stöds inte ännu", "Kräver en nyare version av appen", "(Inget tal hittades)", "Kopierat",
"Dela transkription", "Ingen ljudfil togs emot", "Det går inte att läsa filen", "Transkriberar %1$d filer…", "Transkriberar…", "Filen innehåller inget ljud", "Det gick inte att läsa in modellen", "Nedladdningen av modellen misslyckades (%1$d)", "Inspelning", "Mina transkriptioner",
"Språk", "Sök i transkriptioner", "Rensa", "Inga resultat", "Dela en inspelning, få text", "Språket identifieras automatiskt och allt körs på din telefon. Dina inspelningar lämnar den aldrig.", "Öppna ett röstmeddelande eller en inspelning", "WhatsApp, Telegram, röstinspelare, videofiler", "Tryck på Dela och välj ”Transkribera”", "Du kan dela flera filer samtidigt",
"Texten kommer som en avisering", "och sparas här så att du kan söka och dela", "Tillbaka", "Radera", "Radera den här transkriptionen?", "Avbryt", "I dag %1$s", "I går %1$s", "Språket i varje inspelning identifieras automatiskt. Om ett språk inte finns på telefonen än laddas dess modell (cirka 35 MB) ned första gången den behövs. Nya språk som läggs till i projektet visas här av sig själva.", "Installerad · %1$s",
"Laddar ned… %1$d %%", "Uppdatering tillgänglig", "Ladda ned", "%1$d MB"]

T["da"] = [
"Transskriber", "Transskriber", "Status for transskribering", "Færdige transskriptioner", "Venter…", "Afkoder lyd", "Registrerer sprog · %1$s", "Indlæser model · %1$s", "Downloader model · %1$s", "Transskriberer · %1$s · %2$s",
"Transskription · %1$s", "(Tryk for at se hele teksten)", "Kopiér", "Del", "Transskriberingen mislykkedes", "Sproget understøttes ikke", "%1$s understøttes ikke endnu", "Kræver en nyere version af appen", "(Ingen tale registreret)", "Kopieret",
"Del transskription", "Der blev ikke modtaget en lydfil", "Filen kan ikke læses", "Transskriberer %1$d filer…", "Transskriberer…", "Filen indeholder ingen lyd", "Modellen kunne ikke indlæses", "Download af modellen mislykkedes (%1$d)", "Optagelse", "Mine transskriptioner",
"Sprog", "Søg i transskriptioner", "Ryd", "Ingen resultater", "Del en optagelse, få tekst", "Sproget registreres automatisk, og alt kører på din telefon. Dine optagelser forlader den aldrig.", "Åbn en talebesked eller optagelse", "WhatsApp, Telegram, diktafon, videofiler", "Tryk på Del, og vælg “Transskriber”", "Du kan dele flere filer på én gang",
"Teksten kommer som en notifikation", "og gemmes her, så du kan søge og dele", "Tilbage", "Slet", "Vil du slette denne transskription?", "Annuller", "I dag %1$s", "I går %1$s", "Sproget i hver optagelse registreres automatisk. Hvis et sprog endnu ikke er på telefonen, downloades dets model (ca. 35 MB), første gang der er brug for den. Nye sprog, der føjes til projektet, vises her af sig selv.", "Installeret · %1$s",
"Downloader… %1$d %%", "Opdatering tilgængelig", "Download", "%1$d MB"]

T["nb"] = [
"Transkriber", "Transkriber", "Fremdrift for transkribering", "Ferdige transkripsjoner", "Venter…", "Dekoder lyd", "Gjenkjenner språk · %1$s", "Laster inn modell · %1$s", "Laster ned modell · %1$s", "Transkriberer · %1$s · %2$s",
"Transkripsjon · %1$s", "(Trykk for å se hele teksten)", "Kopier", "Del", "Transkriberingen mislyktes", "Språket støttes ikke", "%1$s støttes ikke ennå", "Krever en nyere versjon av appen", "(Ingen tale oppdaget)", "Kopiert",
"Del transkripsjon", "Ingen lydfil mottatt", "Kan ikke lese denne filen", "Transkriberer %1$d filer…", "Transkriberer…", "Filen inneholder ikke lyd", "Kunne ikke laste inn modellen", "Nedlasting av modellen mislyktes (%1$d)", "Opptak", "Mine transkripsjoner",
"Språk", "Søk i transkripsjoner", "Tøm", "Ingen resultater", "Del et opptak, få tekst", "Språket gjenkjennes automatisk, og alt kjører på telefonen. Opptakene dine forlater den aldri.", "Åpne en talemelding eller et opptak", "WhatsApp, Telegram, lydopptaker, videofiler", "Trykk på Del og velg «Transkriber»", "Du kan dele flere filer samtidig",
"Teksten kommer som et varsel", "og lagres her så du kan søke og dele", "Tilbake", "Slett", "Vil du slette denne transkripsjonen?", "Avbryt", "I dag %1$s", "I går %1$s", "Språket i hvert opptak gjenkjennes automatisk. Hvis et språk ikke finnes på telefonen ennå, lastes modellen (ca. 35 MB) ned første gang den trengs. Nye språk som legges til i prosjektet, dukker opp her av seg selv.", "Installert · %1$s",
"Laster ned… %1$d %%", "Oppdatering tilgjengelig", "Last ned", "%1$d MB"]

T["ro"] = [
"Transcriere", "Transcrie", "Progresul transcrierii", "Transcrieri finalizate", "Se așteaptă…", "Se decodează sunetul", "Se detectează limba · %1$s", "Se încarcă modelul · %1$s", "Se descarcă modelul · %1$s", "Se transcrie · %1$s · %2$s",
"Transcriere · %1$s", "(Atingeți pentru textul complet)", "Copiază", "Distribuie", "Transcrierea a eșuat", "Limbă neacceptată", "%1$s nu este încă acceptată", "Necesită o versiune mai nouă a aplicației", "(Nu s-a detectat vorbire)", "Copiat",
"Distribuie transcrierea", "Nu s-a primit niciun fișier audio", "Fișierul nu poate fi citit", "Se transcriu %1$d fișiere…", "Se transcrie…", "Fișierul nu conține sunet", "Modelul nu a putut fi încărcat", "Descărcarea modelului a eșuat (%1$d)", "Înregistrare", "Transcrierile mele",
"Limbi", "Caută în transcrieri", "Șterge textul", "Niciun rezultat", "Distribuiți o înregistrare, primiți text", "Limba este detectată automat și totul rulează pe telefon. Înregistrările nu părăsesc niciodată dispozitivul.", "Deschideți un mesaj vocal sau o înregistrare", "WhatsApp, Telegram, reportofon, fișiere video", "Atingeți Distribuie și alegeți „Transcrie”", "Puteți distribui mai multe fișiere deodată",
"Textul sosește ca notificare", "și este salvat aici pentru căutare și distribuire", "Înapoi", "Șterge", "Ștergeți această transcriere?", "Anulează", "Azi %1$s", "Ieri %1$s", "Limba fiecărei înregistrări este detectată automat. Dacă o limbă nu este încă pe telefon, modelul ei (circa 35 MB) se descarcă prima dată când e nevoie. Limbile noi adăugate în proiect apar aici de la sine.", "Instalat · %1$s",
"Se descarcă… %1$d%%", "Actualizare disponibilă", "Descarcă", "%1$d MB"]

T["el"] = [
"Απομαγνητοφώνηση", "Απομαγνητοφώνηση", "Πρόοδος απομαγνητοφώνησης", "Έτοιμες απομαγνητοφωνήσεις", "Αναμονή…", "Αποκωδικοποίηση ήχου", "Αναγνώριση γλώσσας · %1$s", "Φόρτωση μοντέλου · %1$s", "Λήψη μοντέλου · %1$s", "Απομαγνητοφώνηση · %1$s · %2$s",
"Κείμενο · %1$s", "(Πατήστε για ολόκληρο το κείμενο)", "Αντιγραφή", "Κοινοποίηση", "Η απομαγνητοφώνηση απέτυχε", "Η γλώσσα δεν υποστηρίζεται", "Τα %1$s δεν υποστηρίζονται ακόμη", "Απαιτείται νεότερη έκδοση της εφαρμογής", "(Δεν εντοπίστηκε ομιλία)", "Αντιγράφηκε",
"Κοινοποίηση κειμένου", "Δεν ελήφθη αρχείο ήχου", "Δεν είναι δυνατή η ανάγνωση του αρχείου", "Απομαγνητοφώνηση %1$d αρχείων…", "Απομαγνητοφώνηση…", "Το αρχείο δεν έχει ήχο", "Δεν ήταν δυνατή η φόρτωση του μοντέλου", "Η λήψη του μοντέλου απέτυχε (%1$d)", "Ηχογράφηση", "Τα κείμενά μου",
"Γλώσσες", "Αναζήτηση στα κείμενα", "Απαλοιφή", "Κανένα αποτέλεσμα", "Κοινοποιήστε μια ηχογράφηση, πάρτε κείμενο", "Η γλώσσα αναγνωρίζεται αυτόματα και όλα γίνονται στο τηλέφωνό σας. Οι ηχογραφήσεις σας δεν φεύγουν ποτέ από αυτό.", "Ανοίξτε ένα φωνητικό μήνυμα ή ηχογράφηση", "WhatsApp, Telegram, εγγραφή ήχου, αρχεία βίντεο", "Πατήστε Κοινοποίηση και επιλέξτε «Απομαγνητοφώνηση»", "Μπορείτε να κοινοποιήσετε πολλά αρχεία μαζί",
"Το κείμενο έρχεται ως ειδοποίηση", "και αποθηκεύεται εδώ για αναζήτηση και κοινοποίηση", "Πίσω", "Διαγραφή", "Διαγραφή αυτού του κειμένου;", "Ακύρωση", "Σήμερα %1$s", "Χθες %1$s", "Η γλώσσα κάθε ηχογράφησης αναγνωρίζεται αυτόματα. Αν μια γλώσσα δεν υπάρχει ακόμη στο τηλέφωνο, το μοντέλο της (περίπου 35 MB) γίνεται λήψη την πρώτη φορά που χρειάζεται. Οι νέες γλώσσες που προστίθενται στο έργο εμφανίζονται εδώ από μόνες τους.", "Εγκατεστημένο · %1$s",
"Λήψη… %1$d%%", "Υπάρχει ενημέρωση", "Λήψη", "%1$d MB"]

T["hu"] = [
"Átírás", "Átírás", "Átírás folyamata", "Kész átiratok", "Várakozás…", "Hang dekódolása", "Nyelv felismerése · %1$s", "Modell betöltése · %1$s", "Modell letöltése · %1$s", "Átírás · %1$s · %2$s",
"Átirat · %1$s", "(Koppintson a teljes szövegért)", "Másolás", "Megosztás", "Az átírás nem sikerült", "A nyelv nem támogatott", "%1$s még nem támogatott", "Az alkalmazás újabb verziója szükséges", "(Nem észlelhető beszéd)", "Másolva",
"Átirat megosztása", "Nem érkezett hangfájl", "A fájl nem olvasható", "%1$d fájl átírása…", "Átírás…", "A fájlban nincs hang", "Nem sikerült betölteni a modellt", "Nem sikerült letölteni a modellt (%1$d)", "Felvétel", "Átirataim",
"Nyelvek", "Keresés az átiratokban", "Törlés", "Nincs találat", "Ossza meg a felvételt, kapja meg a szöveget", "A nyelvet automatikusan felismeri, és minden a telefonján fut. A felvételek soha nem hagyják el.", "Nyisson meg egy hangüzenetet vagy felvételt", "WhatsApp, Telegram, diktafon, videofájlok", "Koppintson a Megosztásra, és válassza az „Átírás” lehetőséget", "Egyszerre több fájlt is megoszthat",
"A szöveg értesítésben érkezik", "és itt elmentődik keresésre és megosztásra", "Vissza", "Törlés", "Törli ezt az átiratot?", "Mégse", "Ma %1$s", "Tegnap %1$s", "Minden felvétel nyelvét automatikusan felismeri. Ha egy nyelv még nincs a telefonon, a modellje (kb. 35 MB) az első alkalommal töltődik le, amikor szükség van rá. A projekthez hozzáadott új nyelvek maguktól megjelennek itt.", "Telepítve · %1$s",
"Letöltés… %1$d%%", "Frissítés érhető el", "Letöltés", "%1$d MB"]

T["th"] = [
"ถอดเสียง", "ถอดเสียง", "ความคืบหน้าการถอดเสียง", "ข้อความที่ถอดเสร็จแล้ว", "กำลังรอ…", "กำลังถอดรหัสเสียง", "กำลังตรวจหาภาษา · %1$s", "กำลังโหลดโมเดล · %1$s", "กำลังดาวน์โหลดโมเดล · %1$s", "กำลังถอดเสียง · %1$s · %2$s",
"ข้อความ · %1$s", "(แตะเพื่อดูข้อความทั้งหมด)", "คัดลอก", "แชร์", "ถอดเสียงไม่สำเร็จ", "ไม่รองรับภาษานี้", "ยังไม่รองรับภาษา%1$s", "ต้องใช้แอปเวอร์ชันใหม่กว่า", "(ไม่พบเสียงพูด)", "คัดลอกแล้ว",
"แชร์ข้อความ", "ไม่ได้รับไฟล์เสียง", "อ่านไฟล์นี้ไม่ได้", "กำลังถอดเสียง %1$d ไฟล์…", "กำลังถอดเสียง…", "ไฟล์นี้ไม่มีเสียง", "โหลดโมเดลไม่ได้", "ดาวน์โหลดโมเดลไม่สำเร็จ (%1$d)", "การบันทึกเสียง", "ข้อความของฉัน",
"ภาษา", "ค้นหาข้อความ", "ล้าง", "ไม่พบผลลัพธ์", "แชร์เสียงบันทึก รับเป็นข้อความ", "ระบบตรวจหาภาษาให้อัตโนมัติ และทุกอย่างทำงานบนโทรศัพท์ของคุณ เสียงบันทึกจะไม่ออกจากเครื่อง", "เปิดข้อความเสียงหรือเสียงบันทึก", "WhatsApp, Telegram, เครื่องบันทึกเสียง, ไฟล์วิดีโอ", "แตะแชร์ แล้วเลือก “ถอดเสียง”", "แชร์หลายไฟล์พร้อมกันได้",
"ข้อความจะส่งมาเป็นการแจ้งเตือน", "และบันทึกไว้ที่นี่เพื่อค้นหาและแชร์", "กลับ", "ลบ", "ลบข้อความนี้ใช่ไหม", "ยกเลิก", "วันนี้ %1$s", "เมื่อวาน %1$s", "ระบบตรวจหาภาษาของแต่ละไฟล์ให้อัตโนมัติ หากยังไม่มีภาษานั้นในโทรศัพท์ โมเดลของภาษา (ประมาณ 35 MB) จะดาวน์โหลดเมื่อจำเป็นครั้งแรก ภาษาใหม่ที่เพิ่มในโปรเจกต์จะแสดงที่นี่เอง", "ติดตั้งแล้ว · %1$s",
"กำลังดาวน์โหลด… %1$d%%", "มีอัปเดต", "ดาวน์โหลด", "%1$d MB"]

ADD = {'': ['Timestamps', 'Text', 'Subtitles (SRT)', 'Subtitles (WebVTT)'], 'iw': ['חותמות זמן', 'טקסט', 'כתוביות (SRT)', 'כתוביות (WebVTT)'], 'ar': ['الطوابع الزمنية', 'نص', 'ترجمة مصاحبة (SRT)', 'ترجمة مصاحبة (WebVTT)'], 'es': ['Marcas de tiempo', 'Texto', 'Subtítulos (SRT)', 'Subtítulos (WebVTT)'], 'pt': ['Marcações de tempo', 'Texto', 'Legendas (SRT)', 'Legendas (WebVTT)'], 'fr': ['Horodatage', 'Texte', 'Sous-titres (SRT)', 'Sous-titres (WebVTT)'], 'de': ['Zeitstempel', 'Text', 'Untertitel (SRT)', 'Untertitel (WebVTT)'], 'it': ['Indicazioni temporali', 'Testo', 'Sottotitoli (SRT)', 'Sottotitoli (WebVTT)'], 'ru': ['Таймкоды', 'Текст', 'Субтитры (SRT)', 'Субтитры (WebVTT)'], 'uk': ['Таймкоди', 'Текст', 'Субтитри (SRT)', 'Субтитри (WebVTT)'], 'tr': ['Zaman damgaları', 'Metin', 'Altyazı (SRT)', 'Altyazı (WebVTT)'], 'pl': ['Znaczniki czasu', 'Tekst', 'Napisy (SRT)', 'Napisy (WebVTT)'], 'nl': ['Tijdstempels', 'Tekst', 'Ondertiteling (SRT)', 'Ondertiteling (WebVTT)'], 'ja': ['タイムスタンプ', 'テキスト', '字幕（SRT）', '字幕（WebVTT）'], 'ko': ['타임스탬프', '텍스트', '자막 (SRT)', '자막 (WebVTT)'], 'zh-rCN': ['时间戳', '文本', '字幕（SRT）', '字幕（WebVTT）'], 'zh-rTW': ['時間戳記', '文字', '字幕（SRT）', '字幕（WebVTT）'], 'hi': ['टाइमस्टैम्प', 'टेक्स्ट', 'सबटाइटल (SRT)', 'सबटाइटल (WebVTT)'], 'in': ['Stempel waktu', 'Teks', 'Subtitel (SRT)', 'Subtitel (WebVTT)'], 'ms': ['Cap masa', 'Teks', 'Sari kata (SRT)', 'Sari kata (WebVTT)'], 'vi': ['Dấu thời gian', 'Văn bản', 'Phụ đề (SRT)', 'Phụ đề (WebVTT)'], 'fa': ['برچسب\u200cهای زمانی', 'متن', 'زیرنویس (SRT)', 'زیرنویس (WebVTT)'], 'cs': ['Časové značky', 'Text', 'Titulky (SRT)', 'Titulky (WebVTT)'], 'sv': ['Tidsstämplar', 'Text', 'Undertexter (SRT)', 'Undertexter (WebVTT)'], 'da': ['Tidsstempler', 'Tekst', 'Undertekster (SRT)', 'Undertekster (WebVTT)'], 'nb': ['Tidsstempler', 'Tekst', 'Undertekster (SRT)', 'Undertekster (WebVTT)'], 'ro': ['Marcaje temporale', 'Text', 'Subtitrări (SRT)', 'Subtitrări (WebVTT)'], 'el': ['Χρονοσημάνσεις', 'Κείμενο', 'Υπότιτλοι (SRT)', 'Υπότιτλοι (WebVTT)'], 'hu': ['Időbélyegek', 'Szöveg', 'Felirat (SRT)', 'Felirat (WebVTT)'], 'th': ['การประทับเวลา', 'ข้อความ', 'คำบรรยาย (SRT)', 'คำบรรยาย (WebVTT)']}
for k, v in ADD.items(): T[k] += v

BRAND = "Privoice"  # store/launcher name, the same in every locale
for v in T.values(): v[0] = BRAND

def esc(v):
    v = html.escape(v, quote=False).replace("'", "\\'").replace('"', '\\"')
    if v.startswith("@") or v.startswith("?"): v = "\\" + v
    return v.replace("\n", "\\n")

root = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "res")
for lang, vals in T.items():
    assert len(vals) == len(KEYS), (lang, len(vals), len(KEYS))
    d = os.path.join(root, "values" + ("-" + lang if lang else ""))
    os.makedirs(d, exist_ok=True)
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<resources>"]
    for k, v in zip(KEYS, vals):
        extra = ' formatted="false"' if ("%%" in v and "%1$" not in v) else ""
        lines.append(f'    <string name="{k}"{extra}>{esc(v)}</string>')
    lines.append("</resources>")
    open(os.path.join(d, "strings.xml"), "w").write("\n".join(lines) + "\n")
print(len(T), "locales,", len(KEYS), "strings")
