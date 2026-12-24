"""Everything that differs per spoken language. To add a language, add one entry here. Standard library only."""
import re

LANGUAGES = {
    'telugu': {
        'voices': {'shruti': 'te-IN-ShrutiNeural', 'mohan': 'te-IN-MohanNeural',  # female, male, female...
                   'ava': 'en-US-AvaMultilingualNeural',  # an English speaker's voice: sounds robotic in Telugu
                   'tarun': 'sarvam:tarun_te_narration', 'kavitha': 'sarvam:kavitha_te_conversation',  # need a key, see sarvam.py
                   'pooja': 'sarvam:pooja_te_conversation'},
        'backup': 'te-IN-ShrutiNeural',
        'style': 'mixing Telugu (Telugu script) with everyday English words (English letters)',
        'learn_name': 'కొత్త పేరు {name}. ప్రతి tone తర్వాత ఒకసారి చెప్పండి, మొత్తం {times} సార్లు.',
        'name_failed': 'సరిగ్గా వినిపించలేదు. పాత పేరే ఉంచాను.',
        'name_learned': 'అయిపోయింది! ఇక నుంచి {name} అని పిలవండి.',
        'learn_voice': 'మీ voice నేర్చుకుంటాను. Tone తర్వాత {seconds} seconds మామూలుగా ఏదైనా మాట్లాడండి. మీరు ఒక్కరే మాట్లాడాలి.',
        'learn_friend': '{name}, మీ voice నేర్చుకుంటాను. Tone తర్వాత {seconds} seconds మామూలుగా మాట్లాడండి. మీరు ఒక్కరే మాట్లాడాలి.',
        'voice_too_short': 'సరిపోయేంత వినిపించలేదు. మళ్ళీ try చేద్దాం.',
        'voice_mixed': 'ఇంకో voice కూడా వినిపించింది. Quiet place లో మళ్ళీ try చేయండి.',
        'voice_learned': 'అయిపోయింది! ఇక నుంచి మీ voice మాత్రమే వింటాను.',
        'friend_learned': 'అయిపోయింది! {name} కూడా ఇప్పుడు నాతో మాట్లాడవచ్చు.',
        'on_it': ['సరే, చూస్తున్నాను.', 'Okay, ఒక్క నిమిషం.', 'సరే, పని మొదలుపెట్టాను.'],
        'still_working': 'ఇంకా పని జరుగుతోంది, కొంచెం time పడుతోంది.',
        'needs_you': 'ఒక చిన్న permission కావాలి. Screen చూసి answer చేయండి.',
        'answer_first': 'ముందు screen మీద ఉన్న question కి answer చేయండి.',
        'go_ahead': 'చెప్పండి, వింటున్నాను.',
        'not_caught': 'మీ మాట వినిపించలేదు. Tone తర్వాత చెప్పండి.',
        'not_known': 'మీ voice గుర్తుపట్టలేకపోయాను. Tone తర్వాత ఇంకోసారి చెప్పండి.',
        'window_changed': 'మధ్యలో window మారిపోయింది. ఇంకోసారి చెప్పండి.',
        'open_claude': 'Claude Code open చేసి, మళ్ళీ పిలవండి.',
        'task_done': 'మీ పని అయిపోయింది. ఒకసారి చూడండి.',
        'task_failed': 'ఏదో problem వచ్చి మధ్యలో ఆగిపోయింది. Screen ఒకసారి చూడండి.',
        'okay': 'సరే!',
        'sleeping': 'సరే, కావాలంటే పిలవండి.',
        'switched_off': 'సరే, పూర్తిగా off అవుతున్నాను. కావాలంటే app open చేసి on చేయండి.',
        'nothing_to_repeat': 'ఇంకా నేను ఏమీ చెప్పలేదు.',
        'may_look': 'ఒక file చూడడానికి permission కావాలి. ఇవ్వనా, వద్దా?',
        'may_look_outside': 'ఈ project బయట ఉన్న ఒక file చూడాలి. Permission ఇస్తారా, వద్దా?',
        'may_edit': 'ఈ project లో ఒక file మార్చాలి. Permission ఇస్తారా, వద్దా?',
        'may_run': 'ఈ project tests run చేయాలి. Permission ఇస్తారా, వద్దా?',
        'learn_answer': 'ఇప్పుడు answers నేర్చుకుంటాను. ప్రతి tone తర్వాత {name} అని చెప్పండి, {times} సార్లు.',
        'answers_learned': 'అయిపోయింది! ఇక చిన్న permissions కి నోటితో answer చెప్పవచ్చు.',
        'answers_alike': 'ఆ రెండు answers ఒకేలా వినిపించాయి. వేరే మాటలతో మళ్ళీ try చేద్దాం.',
    },
    'english': {
        'voices': {'ava': 'en-US-AvaNeural', 'andrew': 'en-US-AndrewNeural', 'emma': 'en-US-EmmaNeural',
                   'brian': 'en-US-BrianNeural', 'neerja': 'en-IN-NeerjaExpressiveNeural', 'prabhat': 'en-IN-PrabhatNeural',
                   # Indian voices of other languages, which read English with an Indian accent
                   'swara': 'hi-IN-SwaraNeural', 'madhur': 'hi-IN-MadhurNeural', 'pallavi': 'ta-IN-PallaviNeural',
                   'valluvar': 'ta-IN-ValluvarNeural', 'sapna': 'kn-IN-SapnaNeural', 'gagan': 'kn-IN-GaganNeural'},
        'backup': 'en-US-EmmaNeural',
        'style': 'in relaxed spoken English: contractions, short sentences, commas where a person would pause for breath',
        'learn_name': 'My new name is {name}. Say it once after each tone, {times} times in all.',
        'name_failed': "I couldn't hear that properly, so I kept the old name.",
        'name_learned': 'All done! From now on, call me {name}.',
        'learn_voice': "I'll learn your voice. After the tone, just talk normally for {seconds} seconds. Only you, please.",
        'learn_friend': "Hi {name}, I'll learn your voice. After the tone, just talk normally for {seconds} seconds. Only you, please.",
        'voice_too_short': "I didn't hear enough. Let's try again.",
        'voice_mixed': 'I heard another voice too. Please try again in a quiet place.',
        'voice_learned': "All done! From now on, I'll listen only to you.",
        'friend_learned': 'All done! {name} can talk to me now, too.',
        'on_it': ["Okay, I'm on it.", 'Sure, give me a moment.', 'Alright, let me check.'],
        'still_working': "I'm still working on it. It's taking a little longer.",
        'needs_you': 'Hey, I need your permission for something. Please check the screen.',
        'answer_first': "There's a question on the screen. Please answer that first.",
        'go_ahead': "Yes, I'm listening. Go ahead.",
        'not_caught': "I didn't hear a message. Go ahead after the tone.",
        'not_known': "I wasn't sure that was your voice. Say it again after the tone.",
        'window_changed': 'The window changed while you spoke. Say it once more.',
        'open_claude': 'Open Claude Code first, then call me again.',
        'task_done': "Your task is finished. Have a look when you're ready.",
        'task_failed': 'Something went wrong, and I had to stop. Please check the screen.',
        'okay': 'Okay!',
        'sleeping': 'Okay, just call me when you need me.',
        'switched_off': 'Okay, I am switching off completely. Open the app to turn me on again.',
        'nothing_to_repeat': "I haven't said anything yet.",
        'may_look': "I need to look at a file. Can I go ahead?",
        'may_look_outside': 'I need to look at a file outside this project. Is that okay?',
        'may_edit': "I need to change a file in this project. Can I go ahead?",
        'may_run': "I need to run this project's own checks. Can I go ahead?",
        'learn_answer': 'Let me learn your answers. After each tone, say {name}. {times} times in all.',
        'answers_learned': 'All done! You can answer small permission questions by voice now.',
        'answers_alike': 'Those two answers sounded too much alike. Let us try again with different words.',
    },
    'hindi': {
        'voices': {'swara': 'hi-IN-SwaraNeural', 'madhur': 'hi-IN-MadhurNeural'},
        'backup': 'hi-IN-SwaraNeural',
        'style': 'in everyday spoken Hindi (Devanagari script) mixed with common English words (English letters)',
        'learn_name': 'मेरा नया नाम {name} है। हर tone के बाद एक बार बोलिए, कुल {times} बार।',
        'name_failed': 'ठीक से सुनाई नहीं दिया। पुराना नाम ही रखा है।',
        'name_learned': 'हो गया! अब से मुझे {name} कहकर बुलाइए।',
        'learn_voice': 'मैं आपकी आवाज़ सीखूँगी। Tone के बाद {seconds} seconds आराम से कुछ भी बोलिए। सिर्फ़ आप बोलिए।',
        'learn_friend': '{name}, मैं आपकी आवाज़ सीखूँगी। Tone के बाद {seconds} seconds आराम से बोलिए। सिर्फ़ आप बोलिए।',
        'voice_too_short': 'पूरा सुनाई नहीं दिया। फिर से try करते हैं।',
        'voice_mixed': 'किसी और की आवाज़ भी आई। शांत जगह पर फिर से try कीजिए।',
        'voice_learned': 'हो गया! अब से मैं सिर्फ़ आपकी आवाज़ सुनूँगी।',
        'friend_learned': 'हो गया! अब {name} भी मुझसे बात कर सकते हैं।',
        'on_it': ['ठीक है, देखती हूँ।', 'एक minute दीजिए।', 'ठीक है, काम शुरू कर दिया।'],
        'still_working': 'अभी काम चल रहा है, थोड़ा time लग रहा है।',
        'needs_you': 'मुझे आपकी permission चाहिए। Screen देख लीजिए।',
        'answer_first': 'पहले screen पर जो सवाल है, उसका जवाब दीजिए।',
        'go_ahead': 'बोलिए, सुन रही हूँ।',
        'not_caught': 'आपकी बात सुनाई नहीं दी। Tone के बाद बोलिए।',
        'not_known': 'आपकी voice पहचान नहीं पाई। Tone के बाद फिर से बोलिए।',
        'window_changed': 'बीच में window बदल गई। एक बार फिर बोलिए।',
        'open_claude': 'पहले Claude Code खोलिए, फिर बुलाइए।',
        'task_done': 'आपका काम हो गया। एक बार देख लीजिए।',
        'task_failed': 'कुछ गड़बड़ हो गई और काम रुक गया। Screen देख लीजिए।',
        'okay': 'ठीक है!',
        'sleeping': 'ठीक है, ज़रूरत हो तो बुला लीजिए।',
        'switched_off': 'ठीक है, मैं पूरी तरह off हो रही हूँ। फिर से on करने के लिए app खोलिए।',
        'nothing_to_repeat': 'मैंने अभी तक कुछ नहीं कहा।',
        'may_look': 'मुझे एक file देखनी है। Permission दें?',
        'may_look_outside': 'इस project के बाहर की एक file देखनी है। Permission दें?',
        'may_edit': 'इस project की एक file बदलनी है। Permission दें?',
        'may_run': 'इस project के tests चलाने हैं। Permission दें?',
        'learn_answer': 'मैं आपके answers सीखूँगी। हर tone के बाद {name} बोलिए, कुल {times} बार।',
        'answers_learned': 'हो गया! अब छोटी permissions का जवाब बोलकर दे सकते हैं।',
        'answers_alike': 'दोनों answers एक जैसे लगे। दूसरे शब्दों से फिर try करते हैं।',
    },
    'tamil': {
        'voices': {'pallavi': 'ta-IN-PallaviNeural', 'valluvar': 'ta-IN-ValluvarNeural'},
        'backup': 'ta-IN-PallaviNeural',
        'style': 'in everyday spoken Tamil (Tamil script) mixed with common English words (English letters)',
        'learn_name': 'என் புது பெயர் {name}. ஒவ்வொரு tone-க்கும் பிறகு ஒரு முறை சொல்லுங்க, மொத்தம் {times} முறை.',
        'name_failed': 'சரியா கேட்கல. பழைய பெயரையே வச்சிருக்கேன்.',
        'name_learned': 'முடிஞ்சது! இனிமேல் என்னை {name} என்று கூப்பிடுங்க.',
        'learn_voice': 'உங்க குரலை கத்துக்கிறேன். Tone-க்கு பிறகு {seconds} seconds சாதாரணமா பேசுங்க. நீங்க மட்டும் பேசணும்.',
        'learn_friend': '{name}, உங்க குரலை கத்துக்கிறேன். Tone-க்கு பிறகு {seconds} seconds சாதாரணமா பேசுங்க. நீங்க மட்டும் பேசணும்.',
        'voice_too_short': 'போதுமான அளவு கேட்கல. மறுபடியும் try பண்ணலாம்.',
        'voice_mixed': 'இன்னொருவர் குரலும் கேட்டது. அமைதியான இடத்தில் மறுபடியும் try பண்ணுங்க.',
        'voice_learned': 'முடிஞ்சது! இனிமேல் உங்க குரலை மட்டும் கேட்பேன்.',
        'friend_learned': 'முடிஞ்சது! இப்போ {name} கூட என்னுடன் பேசலாம்.',
        'on_it': ['சரி, பார்க்கிறேன்.', 'ஒரு நிமிஷம்.', 'சரி, வேலையை ஆரம்பிச்சிட்டேன்.'],
        'still_working': 'இன்னும் வேலை நடக்குது, கொஞ்சம் time ஆகுது.',
        'needs_you': 'உங்க permission வேணும். Screen-ஐ பாருங்க.',
        'answer_first': 'முதல்ல screen-ல இருக்கிற கேள்விக்கு பதில் சொல்லுங்க.',
        'go_ahead': 'சொல்லுங்க, கேட்கிறேன்.',
        'not_caught': 'நீங்க சொன்னது கேட்கலை. Tone-க்கு அப்புறம் சொல்லுங்க.',
        'not_known': 'உங்க voice தெரியலை. Tone-க்கு அப்புறம் மறுபடி சொல்லுங்க.',
        'window_changed': 'நடுவுல window மாறிடுச்சு. இன்னொரு தடவை சொல்லுங்க.',
        'open_claude': 'முதல்ல Claude Code open பண்ணி, மறுபடி கூப்பிடுங்க.',
        'task_done': 'உங்க வேலை முடிஞ்சது. ஒரு முறை பாருங்க.',
        'task_failed': 'ஏதோ problem வந்து வேலை நின்னுடுச்சு. Screen-ஐ பாருங்க.',
        'okay': 'சரி!',
        'sleeping': 'சரி, தேவைப்பட்டா கூப்பிடுங்க.',
        'switched_off': 'சரி, முழுசா off ஆகிறேன். மறுபடி on பண்ண app open பண்ணுங்க.',
        'nothing_to_repeat': 'நான் இன்னும் எதுவும் சொல்லல.',
        'may_look': 'ஒரு file பார்க்கணும். Permission தரலாமா?',
        'may_look_outside': 'இந்த project-க்கு வெளியே உள்ள ஒரு file பார்க்கணும். Permission தரீங்களா?',
        'may_edit': 'இந்த project-ல ஒரு file மாத்தணும். Permission தரலாமா?',
        'may_run': 'இந்த project tests run பண்ணணும். Permission தரலாமா?',
        'learn_answer': 'உங்க answers கத்துக்கிறேன். ஒவ்வொரு tone-க்கும் பிறகு {name} என்று சொல்லுங்க, {times} முறை.',
        'answers_learned': 'முடிஞ்சது! சின்ன permissions-க்கு இனி பேசியே பதில் சொல்லலாம்.',
        'answers_alike': 'ரெண்டு answers-உம் ஒரே மாதிரி கேட்டது. வேற வார்த்தைகளோட மறுபடியும் try பண்ணலாம்.',
    },
    'kannada': {
        'voices': {'sapna': 'kn-IN-SapnaNeural', 'gagan': 'kn-IN-GaganNeural'},
        'backup': 'kn-IN-SapnaNeural',
        'style': 'in everyday spoken Kannada (Kannada script) mixed with common English words (English letters)',
        'learn_name': 'ನನ್ನ ಹೊಸ ಹೆಸರು {name}. ಪ್ರತಿ tone ಆದ ಮೇಲೆ ಒಂದು ಸಲ ಹೇಳಿ, ಒಟ್ಟು {times} ಸಲ.',
        'name_failed': 'ಸರಿಯಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ. ಹಳೆಯ ಹೆಸರನ್ನೇ ಇಟ್ಟಿದ್ದೇನೆ.',
        'name_learned': 'ಆಯ್ತು! ಇನ್ಮೇಲೆ ನನ್ನನ್ನು {name} ಅಂತ ಕರೆಯಿರಿ.',
        'learn_voice': 'ನಿಮ್ಮ ಧ್ವನಿ ಕಲಿಯುತ್ತೇನೆ. Tone ಆದ ಮೇಲೆ {seconds} seconds ಸಾಮಾನ್ಯವಾಗಿ ಮಾತಾಡಿ. ನೀವು ಮಾತ್ರ ಮಾತಾಡಬೇಕು.',
        'learn_friend': '{name}, ನಿಮ್ಮ ಧ್ವನಿ ಕಲಿಯುತ್ತೇನೆ. Tone ಆದ ಮೇಲೆ {seconds} seconds ಸಾಮಾನ್ಯವಾಗಿ ಮಾತಾಡಿ. ನೀವು ಮಾತ್ರ ಮಾತಾಡಬೇಕು.',
        'voice_too_short': 'ಸಾಕಷ್ಟು ಕೇಳಿಸಲಿಲ್ಲ. ಮತ್ತೆ try ಮಾಡೋಣ.',
        'voice_mixed': 'ಇನ್ನೊಬ್ಬರ ಧ್ವನಿಯೂ ಕೇಳಿಸಿತು. ಶಾಂತ ಜಾಗದಲ್ಲಿ ಮತ್ತೆ try ಮಾಡಿ.',
        'voice_learned': 'ಆಯ್ತು! ಇನ್ಮೇಲೆ ನಿಮ್ಮ ಧ್ವನಿ ಮಾತ್ರ ಕೇಳುತ್ತೇನೆ.',
        'friend_learned': 'ಆಯ್ತು! ಈಗ {name} ಕೂಡ ನನ್ನ ಜೊತೆ ಮಾತಾಡಬಹುದು.',
        'on_it': ['ಸರಿ, ನೋಡ್ತೀನಿ.', 'ಒಂದು ನಿಮಿಷ.', 'ಸರಿ, ಕೆಲಸ ಶುರು ಮಾಡಿದ್ದೀನಿ.'],
        'still_working': 'ಇನ್ನೂ ಕೆಲಸ ನಡೀತಿದೆ, ಸ್ವಲ್ಪ time ಆಗ್ತಿದೆ.',
        'needs_you': 'ನಿಮ್ಮ permission ಬೇಕು. Screen ನೋಡಿ.',
        'answer_first': 'ಮೊದಲು screen ಮೇಲಿರುವ ಪ್ರಶ್ನೆಗೆ ಉತ್ತರ ಕೊಡಿ.',
        'go_ahead': 'ಹೇಳಿ, ಕೇಳ್ತಿದ್ದೀನಿ.',
        'not_caught': 'ನಿಮ್ಮ ಮಾತು ಕೇಳಿಸಲಿಲ್ಲ. Tone ಆದ ಮೇಲೆ ಹೇಳಿ.',
        'not_known': 'ನಿಮ್ಮ voice ಗೊತ್ತಾಗಲಿಲ್ಲ. Tone ಆದ ಮೇಲೆ ಮತ್ತೆ ಹೇಳಿ.',
        'window_changed': 'ಮಧ್ಯದಲ್ಲಿ window ಬದಲಾಯಿತು. ಇನ್ನೊಂದು ಸಲ ಹೇಳಿ.',
        'open_claude': 'ಮೊದಲು Claude Code open ಮಾಡಿ, ಮತ್ತೆ ಕರೆಯಿರಿ.',
        'task_done': 'ನಿಮ್ಮ ಕೆಲಸ ಮುಗಿಯಿತು. ಒಂದು ಸಲ ನೋಡಿ.',
        'task_failed': 'ಏನೋ problem ಬಂದು ಕೆಲಸ ನಿಂತುಹೋಯಿತು. Screen ನೋಡಿ.',
        'okay': 'ಸರಿ!',
        'sleeping': 'ಸರಿ, ಬೇಕಾದಾಗ ಕರೆಯಿರಿ.',
        'switched_off': 'ಸರಿ, ಪೂರ್ತಿ off ಆಗ್ತೀನಿ. ಮತ್ತೆ on ಮಾಡೋಕೆ app open ಮಾಡಿ.',
        'nothing_to_repeat': 'ನಾನು ಇನ್ನೂ ಏನೂ ಹೇಳಿಲ್ಲ.',
        'may_look': 'ಒಂದು file ನೋಡಬೇಕು. Permission ಕೊಡ್ತೀರಾ?',
        'may_look_outside': 'ಈ project ಹೊರಗಿನ ಒಂದು file ನೋಡಬೇಕು. Permission ಕೊಡ್ತೀರಾ?',
        'may_edit': 'ಈ project ನಲ್ಲಿ ಒಂದು file ಬದಲಾಯಿಸಬೇಕು. Permission ಕೊಡ್ತೀರಾ?',
        'may_run': 'ಈ project tests run ಮಾಡಬೇಕು. Permission ಕೊಡ್ತೀರಾ?',
        'learn_answer': 'ನಿಮ್ಮ answers ಕಲಿಯುತ್ತೇನೆ. ಪ್ರತಿ tone ಆದ ಮೇಲೆ {name} ಅಂತ ಹೇಳಿ, {times} ಸಲ.',
        'answers_learned': 'ಆಯ್ತು! ಚಿಕ್ಕ permissions ಗೆ ಈಗ ಮಾತಾಡಿ ಉತ್ತರ ಕೊಡಬಹುದು.',
        'answers_alike': 'ಎರಡೂ answers ಒಂದೇ ತರ ಕೇಳಿಸಿತು. ಬೇರೆ ಪದಗಳಿಂದ ಮತ್ತೆ try ಮಾಡೋಣ.',
    },
}
FIXED = ('needs_you', 'go_ahead', 'not_caught', 'not_known', 'window_changed', 'open_claude',
         'answer_first', 'task_done', 'task_failed', 'okay', 'sleeping', 'switched_off', 'nothing_to_repeat', 'may_look', 'may_look_outside', 'may_edit', 'may_run')

# What you can say to Friday itself. Only a message that is nothing but one of these counts; the rest goes to Claude.
COMMANDS = {
    'repeat': ('repeat', 'repeat that', 'repeat it', 'repeat again', 'say that again', 'say it again', 'మళ్ళీ చెప్పు', 'మళ్లీ చెప్పు',
               'మళ్ళీ చెప్పండి', 'ఇంకోసారి చెప్పు', 'malli cheppu', 'फिर से बोलो', 'दोबारा बोलो'),
    'slower': ('speak slower', 'speak slowly', 'talk slower', 'slow down', 'slower', 'నెమ్మదిగా మాట్లాడు', 'నెమ్మదిగా చెప్పు',
               'nemmadiga matladu', 'धीरे बोलो'),
    'faster': ('speak faster', 'talk faster', 'faster', 'speed up', 'వేగంగా మాట్లాడు', 'తొందరగా చెప్పు', 'fast ga matladu', 'तेज़ बोलो'),
    'normal_speed': ('normal speed', 'speak normally', 'talk normally'),
    'sleep': ('go to sleep', 'sleep now', 'stop listening', 'stop talking', 'be quiet', 'పడుకో', 'सो जाओ'),
    'off': ('turn off', 'switch off', 'turn yourself off', 'turn off yourself', 'switch yourself off', 'switch off yourself', 'turn off completely',
            'completely turn off', 'ఆఫ్ అయిపో', 'ఆఫ్ అయిపోండి', 'off అయిపో', 'turn off అయిపో', 'పూర్తిగా ఆఫ్ అయిపో', 'కంప్లీట్ గా ఆఫ్ అయిపో',
            'కంప్లీట్గా ఆఫ్ అయిపో', 'టర్న్ ఆఫ్', 'స్విచ్ ఆఫ్', 'बंद हो जाओ'),
    'settings': ('open settings', 'open the settings', 'open your settings', 'open your window', 'show your window', 'settings open చెయ్యి',
                 'settings open చేయి', 'సెట్టింగ్స్ ఓపెన్ చెయ్యి', 'సెట్టింగ్స్ ఓపెన్ చేయి'),
    'me': ('listen only to me', 'only listen to me', 'only my voice', 'listen to only me', 'listen to me only', 'నా voice మాత్రమే విను'),
    'friends': ('listen to my friends', 'listen to my friends too', 'listen to friends', 'friends mode'),
    'everyone': ('listen to everyone', 'listen to everybody', 'listen to all', 'everyone mode'),
}


def command_in(text, names=()):
    """The command this message is, or None. `names` are what you call Friday: they may be part of it."""
    words = re.sub(r'[^\w\s\u0900-\u0d7f]', ' ', str(text).lower()).split()
    polite = {'please', 'friday', 'hey', 'okay', 'ok', *' '.join(names).lower().split()}
    said = ' '.join(word for word in words if word not in polite)
    return next((command for command, ways in COMMANDS.items() if said in ways), None)


def rate_for(voice, language, speed=0):
    """Speeds that sound like normal talk: the Indian voices read English slowly by themselves."""
    natural = {'en-US': -3, 'te-IN': 5}.get(voice[:5], 22 if language == 'english' else 8)
    return f'{max(-50, min(80, natural + speed)):+d}%'


def voice_for(language, current):
    """The new language's voice that matches the current one: female stays female, male stays male."""
    wanted = list(LANGUAGES[language]['voices'].values())
    for entry in LANGUAGES.values():
        known = list(entry['voices'].values())
        if current in known:
            return wanted[known.index(current) % 2]
    return wanted[0]


def find_voice(name, language):
    """(language, voice) for a voice name: the current language first, then the voice's own language."""
    others = sorted(LANGUAGES, key=lambda other: (other != language, len(LANGUAGES[other]['voices'])))
    return next(((other, LANGUAGES[other]['voices'][name]) for other in others if name in LANGUAGES[other]['voices']), None)


def voice_names():
    return list(dict.fromkeys(name for entry in LANGUAGES.values() for name in entry['voices']))
