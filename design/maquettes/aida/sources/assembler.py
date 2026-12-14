import re, pathlib
ici = pathlib.Path(__file__).parent
head = (ici/"head.html").read_text().strip()
donnees = (ici/"donnees.js").read_text().strip()
J = "M139 133A25 25 0 0 1 189 133V171A71 71 0 0 1 47 171A25 25 0 0 1 97 171A21 21 0 0 0 139 171Z"
E_ = "M159.02 11.14Q164 2 168.98 11.14L177.33 26.45Q179.58 30.56 184.18 31.42L201.32 34.63Q211.55 36.55 204.4 44.11L192.42 56.78Q189.2 60.19 189.81 64.83L192.05 82.13Q193.39 92.45 183.98 87.99L168.23 80.51Q164 78.5 159.77 80.51L144.02 87.99Q134.61 92.45 135.95 82.13L138.19 64.83Q138.8 60.19 135.58 56.78L123.6 44.11Q116.45 36.55 126.68 34.63L143.82 31.42Q148.42 30.56 150.67 26.45Z"
ICONES = {
  "globe": '<circle cx="12" cy="12" r="9"></circle><path d="M3 12h18M12 3c3.2 3.6 3.2 14.4 0 18M12 3c-3.2 3.6-3.2 14.4 0 18"></path>',
  "user": '<circle cx="12" cy="8" r="4"></circle><path d="M4 21c1-4 4-6 8-6s7 2 8 6"></path>',
  "livre": '<path d="M5 4h13v15H7a2 2 0 0 0-2 2z"></path><path d="M5 21V4"></path><path d="M9 8h5"></path>',
  "bouclier": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"></path><path d="M9 12l2 2 4-4"></path>',
  "filtre": '<path d="M4 5h16l-6 7.5V19l-4 2v-8.5z"></path>',
  "bulle": '<path d="M5 19l1.3-3.6A7.5 7.5 0 1 1 9 18.2z"></path><path d="M9 11h6"></path>',
  "liste": '<path d="M9 6h11M9 12h11M9 18h11"></path><path d="M4.5 6h.01M4.5 12h.01M4.5 18h.01"></path>',
  "check": '<path d="M5 12.5l4.5 4.5L19 7"></path>',
  "micro": '<rect x="9" y="3" width="6" height="11" rx="3"></rect><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"></path>',
  "envoi": '<path d="M4 12l16-8-6 16-3-7z"></path>',
  "fleche": '<path d="M5 12h14M13 6l6 6-6 6"></path>',
  "retour": '<path d="M15 5l-7 7 7 7"></path>',
  "horloge": '<circle cx="12" cy="12" r="9"></circle><path d="M12 7v5l3 2"></path>',
  "lien": '<path d="M14 4h6v6M20 4l-9 9"></path><path d="M18 14v5H5V6h5"></path>',
  "eclair": '<path d="M13 3L5 14h6l-1 7 8-11h-6z"></path>',
}
def logo(m):
    t, c1, c2 = m[1], m[2], m[3]
    return f'<svg width="{t}" height="{t}" viewBox="0 0 256 256" aria-hidden="true"><path d="{J}" fill="{c1}"></path><path class="jb-etoile" d="{E_}" fill="{c2}"></path></svg>'
def icone(m):
    nom, t, c = m[1], m[2], m[3]
    return f'<svg width="{t}" height="{t}" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONES[nom]}</svg>'
def aida(m):
    t = m[1]
    return (f'<svg width="{t}" height="{t}" viewBox="0 0 64 64" aria-hidden="true" style="display: block; border-radius: 50%">'
      '<circle cx="32" cy="32" r="32" fill="#F0C67E"></circle>'
      '<path d="M10 66c2-13 11-19.5 22-19.5S52 53 54 66z" fill="#2E1F14"></path>'
      '<path d="M26 47.5l6 7 6-7z" fill="#E3AE55"></path>'
      '<rect x="27.5" y="38" width="9" height="10" rx="4" fill="#85561C"></rect>'
      '<ellipse cx="32" cy="31" rx="10.5" ry="12.5" fill="#A8732F"></ellipse>'
      '<path d="M20.5 30c-1.5-11 4.5-18.5 11.5-18.5S45 19 43.5 30c-2.5-5.5-6.5-8-11.5-8s-9 2.5-11.5 8z" fill="#2E1F14"></path>'
      '<path d="M24 14.5c5-6.5 15-6.5 19.5-.5-5.5-1.5-13-1.8-19.5.5z" fill="#E3AE55"></path>'
      '<circle cx="42.5" cy="13.5" r="3.6" fill="#E3AE55"></circle>'
      '<ellipse cx="28" cy="32" rx="1.3" ry="1.6" fill="#2E1F14"></ellipse><ellipse cx="36" cy="32" rx="1.3" ry="1.6" fill="#2E1F14"></ellipse>'
      '<path d="M28.6 37.2Q32 40.2 35.4 37.2" fill="none" stroke="#2E1F14" stroke-width="1.4" stroke-linecap="round"></path>'
      '<circle cx="21.6" cy="35.5" r="1.7" fill="#E3AE55"></circle><circle cx="42.4" cy="35.5" r="1.7" fill="#E3AE55"></circle>'
      '</svg>')
TOURNE = '<svg class="jb-tourne" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" style="flex: none"><circle cx="12" cy="12" r="9" fill="none" stroke="#5A4532" stroke-width="3"></circle><path d="M12 3a9 9 0 0 1 9 9" fill="none" stroke="#E3AE55" stroke-width="3" stroke-linecap="round"></path></svg>'
FAIT = '<span style="flex: none; width: 20px; height: 20px; border-radius: 50%; background: #E3AE55; display: flex; align-items: center; justify-content: center">@I:check:13:#2E1F14@</span>'
def noeud(m):
    k, ic, titre = m[1], m[2], m[3]
    return ('<div style="position: absolute; {{ %s.cadre }}; box-sizing: border-box; border-radius: 14px; display: flex; align-items: center; gap: 10px; padding: 0 12px; transition: border-color .3s, box-shadow .3s, background .3s">' % k
      + '<div style="flex: none; width: {{ icone }}px; height: {{ icone }}px; border-radius: 10px; background: #47341F; display: flex; align-items: center; justify-content: center">@I:%s:20:#F0C67E@</div>' % ic
      + '<div style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px"><span style="font-size: {{ tTitre }}px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">%s</span>' % titre
      + '<span style="font-size: {{ tSous }}px; line-height: 1.35; color: #E2D3C2">{{ %s.sous }}</span></div>' % k
      + '<sc-if value="{{ %s.actif }}" hint-placeholder-val="{{ false }}"><span style="position: absolute; top: -10px; right: -10px; width: 24px; height: 24px; border-radius: 50%%; background: #2E1F14; display: flex; align-items: center; justify-content: center">%s</span></sc-if><sc-if value="{{ %s.fait }}" hint-placeholder-val="{{ false }}"><span style="position: absolute; top: -10px; right: -10px; border-radius: 50%%; border: 2px solid #2E1F14">%s</span></sc-if></div>' % (k, TOURNE, k, FAIT))
for src in sorted(ici.glob("*.src.html")):
    dest = src.name.replace(".src.html", "")
    dest = dest[0].upper() + dest[1:] + ".dc.html"
    t = src.read_text().replace("@HEAD@", "\n"+head+"\n").replace("@DONNEES@", donnees)
    t = re.sub(r"@LOGO:(\d+):(#\w+):(#\w+)@", logo, t)
    t = re.sub(r"@NOEUD:(\w+):(\w+):([^@]+)@", noeud, t)
    t = re.sub(r"@I:(\w+):(\d+):(#\w+)@", icone, t)
    t = re.sub(r"@NOEUD:(\w+):(\w+):([^@]+)@", noeud, t)
    t = re.sub(r"@AIDA:(\d+)@", aida, t)
    reste = re.sub(r"[\w.-]+@[\w.-]+|@media|@keyframes|@import|@font", "", t)
    assert "@" not in reste, (src.name, reste[reste.index("@")-40:reste.index("@")+40])
    (ici.parent/dest).write_text(t)
    print(dest, len(t))
