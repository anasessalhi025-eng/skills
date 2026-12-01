# Sources et crédits

Idées et seuils repris et réécrits en français ; aucun code copié, les scripts sont écrits pour ce skill.

- **echris6/motion-video-kit** (MIT) : critiques indépendants qui ne voient que l'œuvre, tours CORRIGÉ / PARTIEL / TOUJOURS LÀ, acteur persistant, densité par hiérarchie, plafond de temps figé. https://github.com/echris6/motion-video-kit
- **howseen-ai/claude-motion-design** (MIT) : note sur 10 par plan avec seuil de 8, test « sans le son, une phrase », détection des sauts d'image, bruitages posés sur leur pic. https://github.com/howseen-ai/claude-motion-design
- **HyperFrames** (Apache-2.0) : le moteur de rendu HTML vers vidéo et sa ligne de commande (`transcribe`, `tts`, `lint`, `check`, `snapshot`, `render`), utilisés tels quels, sans code copié. https://github.com/heygen-com/hyperframes
- **Playwright** (Apache-2.0) : pilotage du Chrome installé pour `scripts/capturer.js` (`channel: 'chrome'`, contexte persistant, `deviceScaleFactor`, captures d'élément et de page entière), utilisé tel quel comme dépendance, sans code copié. https://github.com/microsoft/playwright
- **API Gemini, génération de la parole** (documentation Google) : format de requête de `scripts/voix_gemini.py` (`generateContent`, `responseModalities: ["AUDIO"]`, `speechConfig.voiceConfig.prebuiltVoiceConfig.voiceName`, audio PCM 16 bits à 24 kHz). https://ai.google.dev/gemini-api/docs/speech-generation
