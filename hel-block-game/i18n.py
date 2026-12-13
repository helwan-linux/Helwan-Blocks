"""English / Arabic strings. Arabic needs the optional python-arabic-reshaper + python-bidi
(pygame cannot shape Arabic by itself); without them the language option is hidden."""
try:
    import arabic_reshaper
    try:
        from bidi import get_display
    except ImportError:
        from bidi.algorithm import get_display
    AR_OK = True
except Exception:  # pragma: no cover - optional dependency
    AR_OK = False

_lang = "en"


def set_lang(code):
    global _lang
    _lang = "ar" if (code == "ar" and AR_OK) else "en"


def is_ar():
    return _lang == "ar"


def shape(s):
    if _lang == "ar":
        try:
            return get_display(arabic_reshaper.reshape(s))
        except Exception:
            return s
    return s


def raw(key):
    return STR.get(key, {}).get(_lang) or STR.get(key, {}).get("en") or key


def t(key):
    return shape(raw(key))


def _s(**kw):
    return kw


STR = {
    # --- HUD
    "hold": {"en": "HOLD", "ar": "تخزين"},
    "next": {"en": "NEXT", "ar": "التالي"},
    "score": {"en": "SCORE", "ar": "النقاط"},
    "level": {"en": "LEVEL", "ar": "المستوى"},
    "lines": {"en": "LINES", "ar": "الخطوط"},
    "time": {"en": "TIME", "ar": "الوقت"},
    "time_left": {"en": "TIME LEFT", "ar": "الوقت المتبقي"},
    "pps": {"en": "PIECES/SEC", "ar": "قطعة/ث"},
    "pieces": {"en": "PIECES", "ar": "القطع"},
    "goal": {"en": "GOAL", "ar": "الهدف"},
    "rising_in": {"en": "RISING IN", "ar": "صعود الصفوف"},
    "combo": {"en": "COMBO", "ar": "كومبو"},
    "b2b": {"en": "BACK-TO-BACK", "ar": "متتالية"},
    "overdrive": {"en": "OVERDRIVE", "ar": "أوفردرايف"},
    "od_ready": {"en": "READY - PRESS V", "ar": "جاهز - اضغط V"},
    "single": {"en": "SINGLE", "ar": "مفرد"},
    "double": {"en": "DOUBLE", "ar": "مزدوج"},
    "triple": {"en": "TRIPLE", "ar": "ثلاثي"},
    "tetris": {"en": "TETRIS", "ar": "تتريس"},
    "tspin": {"en": "T-SPIN", "ar": "تي-سبين"},
    "mini_tspin": {"en": "MINI T-SPIN", "ar": "ميني تي-سبين"},
    "perfect_clear": {"en": "PERFECT CLEAR!", "ar": "مسح كامل!"},
    "go": {"en": "GO!", "ar": "انطلق!"},
    # --- modes
    "mode_marathon": {"en": "MARATHON", "ar": "ماراثون"},
    "mode_sprint": {"en": "SPRINT 40", "ar": "سباق 40"},
    "mode_ultra": {"en": "ULTRA", "ar": "ألترا"},
    "mode_survival": {"en": "KERNEL PANIC", "ar": "ذعر النواة"},
    "mode_daily": {"en": "DAILY", "ar": "اليومي"},
    "desc_marathon": {"en": "Endless classic. The level rises every 10 lines. Chase the high score.",
                      "ar": "الكلاسيكي بلا نهاية. المستوى يزيد كل 10 خطوط. حطّم رقمك القياسي."},
    "desc_sprint": {"en": "Clear 40 lines as fast as you can. Pure speed.",
                    "ar": "امسح 40 خطًا بأسرع وقت ممكن. سرعة خالصة."},
    "desc_ultra": {"en": "You have 2 minutes. Score as much as you can.",
                   "ar": "عندك دقيقتان فقط. اجمع أكبر عدد من النقاط."},
    "desc_survival": {"en": "Garbage rows rise from below. Clearing lines holds them back. How long can you last?",
                      "ar": "صفوف عشوائية تصعد من تحت. مسح الخطوط يؤخرها. هتصمد قد إيه؟"},
    "desc_daily": {"en": "Everyone gets the same pieces today. One fresh challenge every day.",
                   "ar": "الكل بيلعب بنفس ترتيب القطع النهاردة. تحدٍّ جديد كل يوم."},
    # --- menu & screens
    "m_play": {"en": "PLAY", "ar": "العب"},
    "m_scores": {"en": "HIGH SCORES", "ar": "الأرقام القياسية"},
    "m_profile": {"en": "PROFILE", "ar": "الملف والإنجازات"},
    "m_howto": {"en": "HOW TO PLAY", "ar": "طريقة اللعب"},
    "m_settings": {"en": "SETTINGS", "ar": "الإعدادات"},
    "m_quit": {"en": "QUIT", "ar": "خروج"},
    "tagline": {"en": "The block-stacking game of Helwan Linux", "ar": "لعبة المكعبات الخاصة بحلوان لينكس"},
    "best": {"en": "BEST", "ar": "الأفضل"},
    "hint_nav": {"en": "↑ ↓ Navigate    Enter Select    M Mute    F11 Fullscreen",
                 "ar": "↑ ↓ تنقل    Enter اختيار    M كتم    F11 ملء الشاشة"},
    "hint_modes": {"en": "← → Mode      ↑ ↓ Start level      Enter Play      Esc Back",
                   "ar": "← → الوضع      ↑ ↓ مستوى البداية      Enter ابدأ      Esc رجوع"},
    "hint_settings": {"en": "↑ ↓ Select      ← → Change      Esc Back", "ar": "↑ ↓ اختيار      ← → تغيير      Esc رجوع"},
    "hint_scores": {"en": "← → Switch mode      Esc Back", "ar": "← → تغيير الوضع      Esc رجوع"},
    "hint_back": {"en": "Esc  Back", "ar": "Esc  رجوع"},
    "start_level": {"en": "START LEVEL", "ar": "مستوى البداية"},
    "daily_seed": {"en": "TODAY'S SEED", "ar": "بذرة اليوم"},
    "press_enter": {"en": "PRESS ENTER TO PLAY", "ar": "اضغط Enter للعب"},
    "no_scores": {"en": "No scores yet. Go set one!", "ar": "لا توجد أرقام بعد. ابدأ اللعب!"},
    "date": {"en": "DATE", "ar": "التاريخ"},
    "lifetime": {"en": "LIFETIME STATS", "ar": "إحصائيات مدى الحياة"},
    "achievements": {"en": "ACHIEVEMENTS", "ar": "الإنجازات"},
    "ach_unlocked": {"en": "ACHIEVEMENT UNLOCKED", "ar": "إنجاز جديد"},
    "st_games": {"en": "Games played", "ar": "المباريات"},
    "st_lines": {"en": "Lines cleared", "ar": "الخطوط الممسوحة"},
    "st_pieces": {"en": "Pieces placed", "ar": "القطع المستخدمة"},
    "st_tetrises": {"en": "Tetrises", "ar": "تتريس"},
    "st_tspins": {"en": "T-Spins", "ar": "تي-سبين"},
    "st_pcs": {"en": "Perfect clears", "ar": "مسح كامل"},
    "st_best_combo": {"en": "Best combo", "ar": "أفضل كومبو"},
    "st_best_score": {"en": "Best score", "ar": "أعلى نتيجة"},
    "st_play_time": {"en": "Play time", "ar": "وقت اللعب"},
    # --- settings
    "set_music": {"en": "Music", "ar": "الموسيقى"},
    "set_sfx": {"en": "Sound effects", "ar": "المؤثرات"},
    "set_theme": {"en": "Theme", "ar": "الثيم"},
    "set_ghost": {"en": "Ghost piece", "ar": "ظل القطعة"},
    "set_shake": {"en": "Screen shake", "ar": "اهتزاز الشاشة"},
    "set_particles": {"en": "Particles", "ar": "الجزيئات"},
    "set_das": {"en": "Move delay (DAS)", "ar": "تأخير الحركة (DAS)"},
    "set_arr": {"en": "Move speed (ARR)", "ar": "سرعة التكرار (ARR)"},
    "set_lang": {"en": "Language", "ar": "اللغة"},
    "set_fullscreen": {"en": "Fullscreen", "ar": "ملء الشاشة"},
    "set_back": {"en": "Back", "ar": "رجوع"},
    "theme_helwan": {"en": "Helwan", "ar": "حلوان"},
    "theme_terminal": {"en": "Terminal", "ar": "الطرفية"},
    "theme_synthwave": {"en": "Synthwave", "ar": "نيون"},
    "theme_nile": {"en": "Nile", "ar": "النيل"},
    "on": {"en": "ON", "ar": "تشغيل"},
    "off": {"en": "OFF", "ar": "إيقاف"},
    # --- how to play
    "controls": {"en": "CONTROLS", "ar": "التحكم"},
    "tips": {"en": "RULES & TIPS", "ar": "قواعد ونصائح"},
    "c_move": {"en": "Move", "ar": "تحريك"},
    "c_soft": {"en": "Soft drop", "ar": "نزول سريع"},
    "c_cw": {"en": "Rotate clockwise", "ar": "تدوير مع عقارب الساعة"},
    "c_ccw": {"en": "Rotate counter-clockwise", "ar": "تدوير عكسي"},
    "c_180": {"en": "Rotate 180°", "ar": "تدوير 180°"},
    "c_hard": {"en": "Hard drop", "ar": "إسقاط فوري"},
    "c_hold": {"en": "Hold piece", "ar": "تخزين القطعة"},
    "c_od": {"en": "Activate Overdrive", "ar": "تفعيل الأوفردرايف"},
    "c_pause": {"en": "Pause", "ar": "إيقاف مؤقت"},
    "c_mute": {"en": "Mute", "ar": "كتم الصوت"},
    "c_full": {"en": "Fullscreen", "ar": "ملء الشاشة"},
    "tip_1": {"en": "Tetrises (4 lines), T-Spins and Perfect Clears score big. Chain them for the Back-to-Back x1.5 bonus.",
              "ar": "التتريس (4 خطوط) والتي-سبين والمسح الكامل تعطي نقاطًا ضخمة. اربطها ببعض لمضاعفة 1.5x."},
    "tip_2": {"en": "Clear lines on consecutive pieces to build a COMBO. Every step adds bonus points.",
              "ar": "امسح خطوطًا مع كل قطعة لتبني كومبو. كل درجة تضيف نقاطًا إضافية."},
    "tip_3": {"en": "Clearing fills the OVERDRIVE meter. Press V when it's full: gravity slows and ALL points double for 10 seconds!",
              "ar": "المسح يملأ عداد الأوفردرايف. اضغط V عند الامتلاء: الجاذبية تبطؤ وكل النقاط تتضاعف لمدة 10 ثوانٍ!"},
    "tip_4": {"en": "Pieces slide for half a second after landing. Moving or rotating resets it (up to 15 times), so spin into tight spots.",
              "ar": "القطعة تبقى قابلة للحركة نصف ثانية بعد الهبوط. التحريك أو التدوير يعيد المؤقت (حتى 15 مرة)."},
    "tip_5": {"en": "Kernel Panic: garbage rises from below, clearing delays it. Daily: everyone gets the same pieces today.",
              "ar": "ذعر النواة: صفوف تصعد من تحت والمسح يؤخرها. اليومي: الكل بنفس ترتيب القطع."},
    # --- pause / game over
    "paused": {"en": "PAUSED", "ar": "إيقاف مؤقت"},
    "p_resume": {"en": "Resume", "ar": "متابعة"},
    "p_restart": {"en": "Restart", "ar": "إعادة"},
    "p_settings": {"en": "Settings", "ar": "الإعدادات"},
    "p_to_menu": {"en": "Quit to menu", "ar": "القائمة الرئيسية"},
    "game_over": {"en": "SYSTEM HALTED", "ar": "توقف النظام"},
    "complete": {"en": "COMPLETE!", "ar": "اكتمل التحدي!"},
    "time_up": {"en": "TIME UP!", "ar": "انتهى الوقت!"},
    "new_record": {"en": "NEW RECORD!", "ar": "رقم قياسي جديد!"},
    "rank": {"en": "RANK", "ar": "المركز"},
    "over_hint": {"en": "ENTER  Retry        ESC  Menu", "ar": "Enter إعادة        Esc القائمة"},
    "muted": {"en": "MUTED", "ar": "صامت"},
    # --- achievements
    "ach_first_boot": {"en": "First Boot", "ar": "الإقلاع الأول"},
    "achd_first_boot": {"en": "Clear your first line.", "ar": "امسح أول خط لك."},
    "ach_tetris": {"en": "Tetris!", "ar": "تتريس!"},
    "achd_tetris": {"en": "Clear 4 lines at once.", "ar": "امسح 4 خطوط دفعة واحدة."},
    "ach_spin_doctor": {"en": "Spin Doctor", "ar": "دكتور السبين"},
    "achd_spin_doctor": {"en": "Land a T-Spin Double or better.", "ar": "نفّذ تي-سبين مزدوج أو أكثر."},
    "ach_clean_install": {"en": "Clean Install", "ar": "تثبيت نظيف"},
    "achd_clean_install": {"en": "Achieve a Perfect Clear.", "ar": "حقق مسحًا كاملًا للوحة."},
    "ach_combo_master": {"en": "Combo Master", "ar": "سيد الكومبو"},
    "achd_combo_master": {"en": "Reach a x6 combo.", "ar": "اوصل لكومبو x6."},
    "ach_speed_demon": {"en": "Speed Demon", "ar": "شيطان السرعة"},
    "achd_speed_demon": {"en": "Finish Sprint 40 under 90 seconds.", "ar": "أنهِ سباق 40 في أقل من 90 ثانية."},
    "ach_overclocked": {"en": "Overclocked", "ar": "رفع التردد"},
    "achd_overclocked": {"en": "Activate OVERDRIVE.", "ar": "فعّل الأوفردرايف."},
    "ach_marathoner": {"en": "Marathoner", "ar": "الماراثوني"},
    "achd_marathoner": {"en": "Reach level 10.", "ar": "اوصل للمستوى 10."},
    "ach_b2b_chain": {"en": "Chain Reaction", "ar": "تفاعل متسلسل"},
    "achd_b2b_chain": {"en": "Chain 3 back-to-back clears.", "ar": "نفّذ 3 مسحات صعبة متتالية."},
    "ach_kernel_survivor": {"en": "Kernel Survivor", "ar": "ناجي النواة"},
    "achd_kernel_survivor": {"en": "Survive 2 minutes in Kernel Panic.", "ar": "اصمد دقيقتين في ذعر النواة."},
    "ach_daily_driver": {"en": "Daily Driver", "ar": "سائق يومي"},
    "achd_daily_driver": {"en": "Clear 20+ lines in the Daily mode.", "ar": "امسح 20 خطًا أو أكثر في اليومي."},
    "ach_centurion": {"en": "Centurion", "ar": "المئوي"},
    "achd_centurion": {"en": "Clear 100 lines in total.", "ar": "امسح 100 خط إجمالًا."},
}
