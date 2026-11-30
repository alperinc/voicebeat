# Voice Beat — Ses ikonu promptları

## Nasıl çalışıyor

- Daireyi ve arka planını **program çiziyor**: normalde koyu gri, seçili olunca turuncu ve parlıyor.
- Senin yapay zekâya yaptıracağın şey sadece **karakter/nesne**, arka planı **şeffaf** olacak.
- Aynı resim hem gri hem turuncu zeminde kullanılıyor. Bu yüzden ikonlarda **turuncu kullanma** (seçiliyken zemine karışır) ve **kenarları parlak tut** ki koyu gride de karışmasın.

## Ölçüler

| | |
|---|---|
| Üretim boyutu | **1024 × 1024 px**, kare (1:1) |
| Kaydedilecek dosya | **PNG, şeffaf arka plan**, 512 × 512 ya da 1024 × 1024 |
| Ekranda görünen | 86 px çaplı daire (yüksek DPI'da ~172 px) |
| Güvenli alan | Görselin ortasında, **genişliğin %88'i çapında bir daire**. Dışında kalan her şey kesilir. |
| Karakterin boyutu | Karenin yaklaşık **%75'ini** doldursun, ortalanmış. Kafanın tepesi ve kulaklar kesilmesin. |
| Dosya adı | Aşağıdaki tabloda yazan ad (örn. `robot.png`), bu klasöre koy |

Yapay zekâ şeffaf arka plan veremezse: **düz #00FF00 yeşil** arka planla ürettir, sonra arka planı sil (remove.bg, Photoshop "Remove Background", Canva vb.) ve şeffaf PNG olarak kaydet.

Hepsinin aynı stilde çıkması için:

- İlk beğendiğin görseli sonrakilere **stil referansı** olarak ver (Midjourney `--sref`, ChatGPT'de "aynı stilde" deyip görseli ekle, vb.).
- Hepsini aynı sohbette/oturumda yap.

---

## 1) Ana stil promptu (her ikonun başına ekle)

```
Square 1:1 app avatar icon, 1024x1024 px. A single subject: {SUBJECT}.
Stylized semi-realistic 3D character render, premium game avatar quality, like a modern
voice-changer app icon. Vibrant saturated colors, soft studio key light from the top-left,
strong cool white rim light around the whole silhouette so it reads clearly on both a dark
grey and a bright orange background. Crisp clean edges, high detail but still readable at 64 px.
Composition: centered, head-and-shoulders (or hero shot for objects), facing slightly toward
the viewer. The subject fills about 75% of the canvas and stays completely inside a centered
circle whose diameter is 88% of the canvas width — nothing touches the edges, the top of the
head is not cropped.
Background: fully transparent PNG with alpha. If transparency is impossible, a flat solid pure
#00FF00 green background with no gradient, no shadow and no floor.
```

## 2) Negatif prompt / yasaklar (destekliyorsa ekle, desteklemiyorsa sona "Avoid: ..." diye yaz)

```
text, letters, numbers, logo, watermark, signature, border, frame, circle frame, ring, badge,
sticker outline, UI elements, background scenery, floor, drop shadow on background, vignette,
gradient background, multiple subjects, cropped head, orange as the dominant color, orange
background, blurry, low resolution, extra fingers, deformed face
```

---

## 3) Her ses için {SUBJECT}

| Dosya adı | Ses | {SUBJECT} (İngilizce kısmı prompta yapıştır) |
|---|---|---|
| `clean.png` | Clean Mic | a sleek modern studio condenser microphone on a short black stand, matte black body, polished silver mesh grille, a small cool-white LED, no person |
| `deep.png` | Deep Voice | a calm broad-shouldered man with a full dark beard and a deep chest, half-closed confident eyes, dark navy hoodie, faint indigo sound-wave rings behind his throat |
| `giant.png` | Giant | a huge friendly stone giant, mossy grey granite skin, massive jaw and brow, small glowing blue eyes, looking slightly down at the viewer |
| `chipmunk.png` | Chipmunk | a cute cartoon chipmunk with big puffed cheeks and huge shiny eyes, singing happily into a tiny microphone, brown and cream fur with clear stripes |
| `baby.png` | Baby | an adorable chubby toddler with big curious eyes, rosy cheeks and a pastel blue pacifier, soft mint onesie, a single curl of hair |
| `male-to-female.png` | Male → Female | a stylish young woman with long flowing magenta-pink hair, confident smile, pop-star look, small hoop earrings, teal jacket |
| `female-to-male.png` | Female → Male | a confident young man with short styled dark hair and a neat short beard, black leather jacket over a white t-shirt, slight smirk |
| `robot.png` | Robot | a friendly humanoid robot head, glossy white and chrome panels, glowing cyan visor eyes, small antenna, visible speaker grille mouth |
| `dalek.png` | Dalek | a sinister armored cyborg head with a battered gunmetal faceplate, a round speaker-grille mouth, a single glowing green eye lens, exposed cables |
| `demon.png` | Demon | a menacing horned demon, deep crimson skin, long curved black horns, glowing red eyes, sharp grin, dark smoke wisps around the shoulders |
| `alien.png` | Alien | a classic alien with a large smooth head, huge glossy black almond eyes, iridescent teal-green skin, tiny mysterious smile |
| `ghost.png` | Ghost | a translucent white spectral ghost with hollow glowing pale-blue eyes and an open wailing mouth, wispy flowing tail, cold blue glow |
| `radio.png` | Radio | a vintage 1950s tube radio, dark walnut wood cabinet, cream dial with a needle, fabric speaker, small electric-blue static sparks around it, no person |
| `telephone.png` | Telephone | a retro glossy red rotary telephone with its handset lifted, coiled cord, tiny white sound lines coming from the earpiece, no person |
| `megaphone.png` | Megaphone | a white and red megaphone / bullhorn seen at a three-quarter angle, with bold white sound-blast lines coming out of the bell, no person |
| `cave.png` | Cave | a dark rocky cave entrance with stalactites and glowing blue crystals inside, faint concentric echo ripples, framed like an object icon |
| `stadium.png` | Stadium Announcer | an energetic middle-aged sports announcer in a navy suit and headset shouting excitedly, one hand raised, blue stadium floodlight glow behind him |
| `autotune.png` | Auto-Tune | a glamorous futuristic pop singer with chrome headphones, holographic pink-purple outfit, singing with eyes closed, neon music notes floating around |
| `drunk.png` | Drunk | a cheerful tipsy man with a red nose and rosy cheeks, dizzy spiral eyes, lopsided grin, holding up a foamy beer mug, slightly tilted head |
| `whisper.png` | Whisper | a mysterious hooded figure in a dark teal cloak holding one finger to its lips in a "shh" gesture, face half in shadow, soft blue mist |
| `custom_perili-radyo.png` | Haunted Radio | a haunted vintage radio glowing with eerie green light, a faint spectral face appearing in the speaker cloth, ghostly mist curling around it |

---

## Örnek: tam prompt (Robot)

```
Square 1:1 app avatar icon, 1024x1024 px. A single subject: a friendly humanoid robot head,
glossy white and chrome panels, glowing cyan visor eyes, small antenna, visible speaker grille
mouth. Stylized semi-realistic 3D character render, premium game avatar quality, like a modern
voice-changer app icon. Vibrant saturated colors, soft studio key light from the top-left,
strong cool white rim light around the whole silhouette so it reads clearly on both a dark grey
and a bright orange background. Crisp clean edges, high detail but still readable at 64 px.
Composition: centered, head-and-shoulders, facing slightly toward the viewer. The subject fills
about 75% of the canvas and stays completely inside a centered circle whose diameter is 88% of
the canvas width — nothing touches the edges, the top of the head is not cropped.
Background: fully transparent PNG with alpha. If transparency is impossible, a flat solid pure
#00FF00 green background with no gradient, no shadow and no floor.
Avoid: text, logo, watermark, border, circle frame, badge, background scenery, floor, shadow,
vignette, multiple subjects, cropped head, orange as the dominant color.
```

## Kontrol listesi (kaydetmeden önce)

- [ ] Arka plan gerçekten şeffaf mı? Yeşil kenar artığı kaldı mı?
- [ ] Karakter ortada mı ve %88'lik dairenin içinde mi?
- [ ] Turuncu ağırlıklı değil mi?
- [ ] Dosya adı tablodaki gibi mi (küçük harf, `.png`)?

Kaydettikten sonra programı yeniden aç. Exe kullanıyorsan dosyaları `dist\Voice Beat\assets\voices\` klasörüne de koy.
