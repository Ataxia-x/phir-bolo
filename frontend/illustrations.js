// Original cut-out style illustrations drawn for Phir Bolo (no copyright issues, no emoji).
// Each is a self-contained SVG on a transparent background with a soft ground shadow,
// in one consistent palette, so pictures look calm and clear for older eyes.
// Families can always replace a picture with a real photo (best for naming practice).

const ART = (() => {
  const shadow = (cx = 100, w = 62, y = 182) => `<ellipse cx="${cx}" cy="${y}" rx="${w}" ry="9" fill="#1d2b2b" opacity=".10"/>`;
  const svg = (body, defs = "") => `<svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg" role="img">${defs ? `<defs>${defs}</defs>` : ""}${body}</svg>`;
  const lg = (id, a, b, x2 = 0, y2 = 1) => `<linearGradient id="${id}" x1="0" y1="0" x2="${x2}" y2="${y2}"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;

  const A = {};

  A.water = svg(`${shadow(100, 46)}
    <path d="M62 40 h76 l-10 136 a8 8 0 0 1-8 7 h-40 a8 8 0 0 1-8-7z" fill="url(#gl)" stroke="#9cc9d6" stroke-width="3"/>
    <path d="M67 86 h66 l-6 88 a6 6 0 0 1-6 5 h-42 a6 6 0 0 1-6-5z" fill="url(#wt)"/>
    <ellipse cx="100" cy="86" rx="33" ry="5" fill="#bfe8f5"/>
    <path d="M76 50 l5 118" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".7"/>
    <circle cx="112" cy="120" r="4" fill="#fff" opacity=".6"/><circle cx="104" cy="146" r="3" fill="#fff" opacity=".6"/>
    <path d="M150 34 c10 14 14 22 14 29 a14 14 0 0 1-28 0 c0-7 4-15 14-29z" fill="#4fb3d9"/>
    <path d="M144 60 a7 7 0 0 0 7 7" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round"/>`,
    lg("gl", "#f4fbfd", "#e3f3f8") + lg("wt", "#6cc6e6", "#2f8fc0"));

  A.tea = svg(`${shadow(100, 70)}
    <ellipse cx="100" cy="168" rx="66" ry="14" fill="#e9dccb"/><ellipse cx="100" cy="164" rx="52" ry="9" fill="#f6ede1"/>
    <path d="M52 92 h96 l-8 58 a14 14 0 0 1-14 12 h-52 a14 14 0 0 1-14-12z" fill="url(#cup)"/>
    <path d="M146 104 c22 0 24 34 -4 36" stroke="#c0623b" stroke-width="10" fill="none" stroke-linecap="round"/>
    <ellipse cx="100" cy="92" rx="48" ry="10" fill="#b8733e"/><ellipse cx="100" cy="92" rx="40" ry="6" fill="#d39a5e"/>
    <path d="M64 108 c18 6 54 6 72 0" stroke="#fff" stroke-width="4" opacity=".35" fill="none"/>
    <path d="M84 74 c-8-10 8-16 0-28 M100 72 c-8-12 8-18 0-32 M116 74 c-8-10 8-16 0-28" stroke="#c9b8a6" stroke-width="5" fill="none" stroke-linecap="round" opacity=".8"/>`,
    lg("cup", "#e9875a", "#c0623b"));

  A.food = svg(`${shadow(100, 76)}
    <ellipse cx="100" cy="132" rx="80" ry="40" fill="url(#plate)" stroke="#b9c3c6" stroke-width="2"/>
    <ellipse cx="100" cy="128" rx="66" ry="31" fill="#eef2f3"/>
    <ellipse cx="72" cy="126" rx="28" ry="16" fill="#fffaf0"/>
    <g fill="#fff"><ellipse cx="62" cy="122" rx="5" ry="3"/><ellipse cx="74" cy="118" rx="5" ry="3"/><ellipse cx="80" cy="128" rx="5" ry="3"/><ellipse cx="66" cy="132" rx="5" ry="3"/></g>
    <ellipse cx="124" cy="112" rx="20" ry="10" fill="#9a6b2d"/><ellipse cx="124" cy="110" rx="16" ry="7" fill="#f2b33d"/>
    <ellipse cx="132" cy="138" rx="20" ry="10" fill="#9a6b2d"/><ellipse cx="132" cy="136" rx="16" ry="7" fill="#7cae4a"/>
    <path d="M96 140 a26 14 0 0 1 30 18" fill="#e7b46a" stroke="#c98d3f" stroke-width="2"/>
    <circle cx="105" cy="148" r="2.5" fill="#c98d3f"/><circle cx="114" cy="152" r="2" fill="#c98d3f"/>`,
    `<radialGradient id="plate"><stop offset=".7" stop-color="#dfe6e8"/><stop offset="1" stop-color="#c7d1d4"/></radialGradient>`);

  A.yes = svg(`${shadow(100, 52)}
    <circle cx="100" cy="96" r="72" fill="#e3f4ea"/>
    <path d="M70 92 h20 l14-34 c3-8 18-6 18 4 l-4 26 h28 a12 12 0 0 1 12 14 l-8 40 a12 12 0 0 1-12 10 h-48 a6 6 0 0 1-6-6z" fill="url(#skin)" stroke="#b87a4b" stroke-width="2.5"/>
    <rect x="54" y="90" width="20" height="66" rx="5" fill="#2e8b57"/>
    <path d="M112 112 h30 M110 128 h30 M108 144 h28" stroke="#b87a4b" stroke-width="2.5" stroke-linecap="round" opacity=".6"/>`,
    lg("skin", "#f6c79e", "#e0a274"));

  A.no = svg(`${shadow(100, 52)}
    <circle cx="100" cy="96" r="72" fill="#fbe6e5"/>
    <path d="M78 150 v-62 a8 8 0 0 1 16 0 v-24 a8 8 0 0 1 16 0 v-6 a8 8 0 0 1 16 0 v12 a8 8 0 0 1 16 0 v44 c0 26-14 46-36 46 h-6 c-12 0-18-4-22-10z" fill="url(#skin2)" stroke="#b87a4b" stroke-width="2.5"/>
    <path d="M78 112 c-10-8-22-2-18 8 l14 26" fill="url(#skin2)" stroke="#b87a4b" stroke-width="2.5"/>
    <circle cx="146" cy="56" r="20" fill="#d9534f"/><path d="M138 48 l16 16 M154 48 l-16 16" stroke="#fff" stroke-width="5" stroke-linecap="round"/>`,
    lg("skin2", "#f6c79e", "#e0a274"));

  A.medicine = svg(`${shadow(100, 66)}
    <rect x="58" y="56" width="62" height="110" rx="14" fill="url(#bot)"/>
    <rect x="52" y="38" width="74" height="26" rx="8" fill="#f2f5f6" stroke="#c9d3d6" stroke-width="2"/>
    <rect x="66" y="88" width="46" height="46" rx="6" fill="#fff"/>
    <path d="M89 98 v26 M76 111 h26" stroke="#d9534f" stroke-width="7" stroke-linecap="round"/>
    <rect x="70" y="64" width="6" height="90" rx="3" fill="#fff" opacity=".35"/>
    <g transform="rotate(-30 150 150)"><rect x="128" y="138" width="46" height="22" rx="11" fill="#f2a541"/><rect x="151" y="138" width="23" height="22" rx="11" fill="#fff" stroke="#e7d7bf" stroke-width="2"/><rect x="151" y="138" width="10" height="22" fill="#fff"/></g>
    <circle cx="146" cy="104" r="11" fill="#fff" stroke="#e1e7e9" stroke-width="2"/><path d="M139 104 h14" stroke="#c9d3d6" stroke-width="2"/>`,
    lg("bot", "#3aa39c", "#0f5c5c"));

  A.home = svg(`${shadow(100, 74)}
    <rect x="48" y="86" width="104" height="90" rx="6" fill="url(#wall)"/>
    <path d="M36 94 l64-56 l64 56 a6 6 0 0 1-8 8 l-56-48 l-56 48 a6 6 0 0 1-8-8z" fill="#c0623b"/>
    <path d="M44 88 l56-48 l56 48" fill="#d9744a" opacity=".0"/>
    <rect x="86" y="120" width="30" height="56" rx="4" fill="#0f5c5c"/><circle cx="109" cy="150" r="2.5" fill="#f2a541"/>
    <rect x="58" y="108" width="20" height="20" rx="3" fill="#bfe8f5" stroke="#fff" stroke-width="3"/>
    <rect x="126" y="108" width="20" height="20" rx="3" fill="#bfe8f5" stroke="#fff" stroke-width="3"/>
    <rect x="130" y="50" width="12" height="26" fill="#9a4a2b"/>
    <path d="M150 176 c-4-14 10-20 14-8 c4-12 18-4 12 8z" fill="#7cae4a"/>`,
    lg("wall", "#fff3df", "#f6dcb4"));

  A.sleep = svg(`${shadow(100, 78)}
    <rect x="26" y="112" width="148" height="38" rx="10" fill="#2f6fb3"/>
    <rect x="26" y="98" width="148" height="26" rx="10" fill="#e5eef9"/>
    <rect x="34" y="84" width="46" height="26" rx="12" fill="#fff" stroke="#d3dff0" stroke-width="2"/>
    <path d="M70 102 c30-10 70-10 104-4 v22 h-104z" fill="#6c9bd6"/>
    <rect x="22" y="70" width="12" height="96" rx="6" fill="#8a5a3c"/><rect x="166" y="96" width="12" height="70" rx="6" fill="#8a5a3c"/>
    <path d="M150 30 a22 22 0 1 0 22 30 a18 18 0 0 1-22-30z" fill="#f2c14e"/>
    <text x="112" y="62" font-family="Figtree, sans-serif" font-weight="800" font-size="20" fill="#6c9bd6">z</text>
    <text x="124" y="46" font-family="Figtree, sans-serif" font-weight="800" font-size="14" fill="#6c9bd6">z</text>`);

  A.pain = svg(`${shadow(100, 50)}
    <path d="M60 176 c0-30 18-44 40-44 s40 14 40 44z" fill="#2f6fb3"/>
    <circle cx="100" cy="88" r="44" fill="url(#skin3)"/>
    <path d="M56 80 c4-34 26-44 44-44 s40 10 44 44 c-10-12-26-18-44-18 s-36 6-44 18z" fill="#3b3b4a"/>
    <path d="M62 70 c20-6 56-6 76 0 l-2 14 c-20-6-52-6-72 0z" fill="#fff" stroke="#e1e7e9" stroke-width="2"/>
    <path d="M80 92 q6-5 12 0 M108 92 q6-5 12 0" stroke="#3b3b4a" stroke-width="3.5" fill="none" stroke-linecap="round"/>
    <path d="M88 114 q12-8 24 0" stroke="#a04a3b" stroke-width="3.5" fill="none" stroke-linecap="round"/>
    <path d="M150 52 l10-14 l-2 12 l12-4 l-12 16 l2-10z" fill="#d9534f"/><path d="M44 58 l-10-10 m6 18 l-12 0" stroke="#d9534f" stroke-width="4" stroke-linecap="round"/>`,
    lg("skin3", "#f6c79e", "#e6ad80"));

  A.help = svg(`${shadow(100, 56)}
    <circle cx="100" cy="94" r="70" fill="#fdf0dc"/>
    <path d="M100 162 c-6 0-10-4-10-10 v-62 c0-14 4-34 8-46 c1-3 4-3 4 0 c4 12 8 32 8 46 v62 c0 6-4 10-10 10z" fill="none"/>
    <path d="M98 42 c-8 18-30 44-30 74 c0 18 12 34 30 40z" fill="url(#skin4)" stroke="#b87a4b" stroke-width="2.5"/>
    <path d="M102 42 c8 18 30 44 30 74 c0 18-12 34-30 40z" fill="url(#skin4)" stroke="#b87a4b" stroke-width="2.5"/>
    <path d="M70 150 h60 l6 22 h-72z" fill="#f2a541"/>
    <path d="M50 70 l-10-6 M150 70 l10-6 M58 46 l-6-8 M142 46 l6-8" stroke="#f2a541" stroke-width="4" stroke-linecap="round"/>`,
    lg("skin4", "#f6c79e", "#e0a274"));

  A.name = svg(`${shadow(100, 54)}
    <path d="M52 178 c0-34 22-50 48-50 s48 16 48 50z" fill="#f2a541"/>
    <path d="M86 132 l14 16 l14-16" fill="#fff"/>
    <circle cx="100" cy="88" r="42" fill="url(#skin5)"/>
    <path d="M58 86 c-2-34 22-50 44-50 c26 0 44 18 40 46 c-6-14-18-22-30-22 c-14 0-20 8-32 8 c-10 0-16 6-22 18z" fill="#2b2b38"/>
    <circle cx="86" cy="94" r="4" fill="#2b2b38"/><circle cx="116" cy="94" r="4" fill="#2b2b38"/>
    <path d="M88 112 q12 10 24 0" stroke="#a04a3b" stroke-width="3.5" fill="none" stroke-linecap="round"/>
    <circle cx="78" cy="106" r="5" fill="#f08c7a" opacity=".5"/><circle cx="124" cy="106" r="5" fill="#f08c7a" opacity=".5"/>`,
    lg("skin5", "#f3c094", "#e2a173"));

  A.mother = svg(`${shadow(100, 58)}
    <path d="M46 180 c0-38 24-54 54-54 s54 16 54 54z" fill="#c0567a"/>
    <path d="M70 132 c18 24 44 34 76 30 l6 18 h-52 c-14-8-26-26-30-48z" fill="#f2a541" opacity=".9"/>
    <circle cx="100" cy="38" r="16" fill="#9a9aa6"/>
    <circle cx="100" cy="88" r="40" fill="url(#skin6)"/>
    <path d="M60 84 c0-30 18-44 40-44 s40 14 40 44 c-4-14-14-24-28-26 c-4 6-20 8-30 4 c-12 4-20 12-22 22z" fill="#a9a9b4"/>
    <circle cx="100" cy="72" r="3.5" fill="#c0392b"/>
    <path d="M80 94 q6-5 12 0 M108 94 q6-5 12 0" stroke="#2b2b38" stroke-width="3.5" fill="none" stroke-linecap="round"/>
    <path d="M88 110 q12 9 24 0" stroke="#a04a3b" stroke-width="3.5" fill="none" stroke-linecap="round"/>
    <circle cx="76" cy="104" r="5" fill="#f08c7a" opacity=".5"/><circle cx="124" cy="104" r="5" fill="#f08c7a" opacity=".5"/>
    <path d="M70 126 c-8 10-10 26-6 44" stroke="#f2a541" stroke-width="8" fill="none" stroke-linecap="round"/>`,
    lg("skin6", "#e9b98d", "#d39a6c"));

  A.call = svg(`${shadow(100, 46)}
    <rect x="62" y="30" width="76" height="146" rx="16" fill="#1d2b2b"/>
    <rect x="68" y="44" width="64" height="112" rx="8" fill="url(#scr)"/>
    <circle cx="100" cy="88" r="18" fill="#fff" opacity=".9"/><circle cx="100" cy="84" r="7" fill="#f2a541"/><path d="M88 98 a12 10 0 0 1 24 0" fill="#f2a541"/>
    <circle cx="100" cy="132" r="12" fill="#2e8b57"/>
    <path d="M95 128 c1 4 4 7 8 8 l2-2 l-3-3 l-2 1 c-1-1-2-2-2-3 l1-2 l-3-3z" fill="#fff"/>
    <path d="M150 60 a20 20 0 0 1 0 28 M160 50 a34 34 0 0 1 0 48" stroke="#2e8b57" stroke-width="5" fill="none" stroke-linecap="round"/>`,
    lg("scr", "#e3f1ef", "#bfe1dc"));

  A.phrase = svg(`${shadow(100, 60)}
    <path d="M34 50 a16 16 0 0 1 16-16 h100 a16 16 0 0 1 16 16 v56 a16 16 0 0 1-16 16 h-62 l-26 22 v-22 h-12 a16 16 0 0 1-16-16z" fill="url(#bub)"/>
    <rect x="56" y="58" width="64" height="9" rx="4.5" fill="#fff"/><rect x="56" y="78" width="88" height="9" rx="4.5" fill="#fff" opacity=".8"/>
    <circle cx="150" cy="156" r="22" fill="#f2a541"/><path d="M142 156 h16 M150 148 v16" stroke="#fff" stroke-width="5" stroke-linecap="round"/>`,
    lg("bub", "#1d8a84", "#0f5c5c"));

  A.count = svg(`${shadow(100, 74)}
    ${[["#0f5c5c", 34, 110, "1"], ["#f2a541", 82, 110, "2"], ["#2f6fb3", 130, 110, "3"], ["#2e8b57", 58, 62, "4"], ["#c0567a", 106, 62, "5"]]
      .map(([c, x, y, n]) => `<rect x="${x}" y="${y}" width="44" height="44" rx="10" fill="${c}"/><rect x="${x}" y="${y}" width="44" height="12" rx="6" fill="#fff" opacity=".18"/><text x="${x + 22}" y="${y + 32}" text-anchor="middle" font-family="Figtree, sans-serif" font-weight="800" font-size="26" fill="#fff">${n}</text>`).join("")}
    <rect x="30" y="156" width="148" height="12" rx="6" fill="#e9dccb"/>`);

  A.ddk = svg(`${shadow(100, 58)}
    <path d="M40 100 c20-30 40-34 60-22 c20-12 40-8 60 22 c-20 34-40 46-60 46 s-40-12-60-46z" fill="url(#lip)"/>
    <path d="M44 100 c30 8 82 8 112 0" stroke="#8f2f3f" stroke-width="5" fill="none" stroke-linecap="round"/>
    <path d="M64 88 c10-6 24-6 30 0" stroke="#fff" stroke-width="4" opacity=".4" fill="none" stroke-linecap="round"/>
    <g font-family="Figtree, sans-serif" font-weight="800" fill="#f2a541"><text x="22" y="50" font-size="24">pa</text><text x="86" y="36" font-size="24">ta</text><text x="150" y="50" font-size="24">ka</text></g>`,
    lg("lip", "#e8707f", "#c0475a"));

  A.loud = svg(`${shadow(100, 60)}
    <path d="M40 84 h26 l62-36 v104 l-62-36 h-26a8 8 0 0 1-8-8v-16a8 8 0 0 1 8-8z" fill="url(#meg)"/>
    <rect x="52" y="116" width="18" height="40" rx="6" fill="#0f5c5c"/>
    <path d="M146 76 a30 30 0 0 1 0 48 M160 62 a50 50 0 0 1 0 76" stroke="#f2a541" stroke-width="7" fill="none" stroke-linecap="round"/>
    <rect x="124" y="46" width="10" height="108" rx="5" fill="#0f5c5c"/>`,
    lg("meg", "#f6b85b", "#e08a2e"));

  A.sing = svg(`${shadow(100, 54)}
    <path d="M78 48 l70-16 v94" stroke="#0f5c5c" stroke-width="9" fill="none" stroke-linejoin="round"/>
    <path d="M78 48 v96" stroke="#0f5c5c" stroke-width="9"/>
    <ellipse cx="62" cy="146" rx="22" ry="16" fill="#0f5c5c" transform="rotate(-20 62 146)"/>
    <ellipse cx="132" cy="128" rx="22" ry="16" fill="#0f5c5c" transform="rotate(-20 132 128)"/>
    <path d="M78 64 l70-16" stroke="#0f5c5c" stroke-width="9"/>
    <circle cx="40" cy="60" r="8" fill="#f2a541"/><circle cx="168" cy="160" r="6" fill="#f2a541"/><circle cx="168" cy="70" r="5" fill="#c0567a"/>`);

  A.repeat = svg(`${shadow(100, 56)}
    <path d="M70 60 a40 40 0 0 1 72 24 c0 22-18 26-20 42 c-2 18-12 30-28 30 c-12 0-20-8-22-18" fill="none" stroke="url(#ear)" stroke-width="16" stroke-linecap="round"/>
    <path d="M90 86 a14 14 0 0 1 26 4 c0 10-10 12-10 22" fill="none" stroke="#e0a274" stroke-width="9" stroke-linecap="round"/>
    <path d="M30 86 a24 24 0 0 1 0 34 M18 74 a40 40 0 0 1 0 58" stroke="#f2a541" stroke-width="6" fill="none" stroke-linecap="round" transform="translate(172 0) scale(-1 1)"/>`,
    lg("ear", "#f6c79e", "#e0a274"));

  A.naming = svg(`${shadow(100, 70)}
    <rect x="30" y="36" width="140" height="120" rx="12" fill="#c98d3f"/><rect x="42" y="48" width="116" height="96" rx="6" fill="#e3f1ef"/>
    <circle cx="128" cy="76" r="12" fill="#f2c14e"/>
    <path d="M42 136 l34-40 l26 28 l18-18 l38 38v-8 l0 0 v6 a4 4 0 0 1-4 4h-108a4 4 0 0 1-4-4z" fill="#2e8b57"/>
    <circle cx="160" cy="150" r="22" fill="#0f5c5c"/><text x="160" y="160" text-anchor="middle" font-family="Figtree, sans-serif" font-weight="800" font-size="28" fill="#fff">?</text>`);

  A.plan = svg(`${shadow(100, 64)}
    <rect x="40" y="40" width="120" height="132" rx="16" fill="#fff" stroke="#d9e4e2" stroke-width="3"/>
    <rect x="40" y="40" width="120" height="34" rx="16" fill="#0f5c5c"/><rect x="40" y="58" width="120" height="16" fill="#0f5c5c"/>
    <rect x="66" y="30" width="10" height="22" rx="5" fill="#f2a541"/><rect x="124" y="30" width="10" height="22" rx="5" fill="#f2a541"/>
    ${[90, 116, 142].map((y, i) => `<rect x="58" y="${y}" width="16" height="16" rx="4" fill="${i < 2 ? "#2e8b57" : "#e3ecea"}"/>${i < 2 ? `<path d="M61 ${y + 8} l4 4 l7-8" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round"/>` : ""}<rect x="82" y="${y + 4}" width="${60 - i * 10}" height="8" rx="4" fill="#d9e4e2"/>`).join("")}`);

  A.check = svg(`${shadow(100, 54)}
    <circle cx="100" cy="98" r="64" fill="#e5eef9"/>
    <rect x="62" y="56" width="62" height="80" rx="8" fill="#fff" stroke="#2f6fb3" stroke-width="4"/>
    <path d="M74 76 h38 M74 92 h38 M74 108 h24" stroke="#9db8dc" stroke-width="5" stroke-linecap="round"/>
    <circle cx="124" cy="132" r="22" fill="none" stroke="#0f5c5c" stroke-width="7"/><path d="M140 148 l18 18" stroke="#0f5c5c" stroke-width="9" stroke-linecap="round"/>`);

  A.custom = svg(`${shadow(100, 52)}
    <path d="M100 34 l18 38 l42 6 l-30 29 l7 42 l-37-20 l-37 20 l7-42 l-30-29 l42-6z" fill="url(#st)" stroke="#e08a2e" stroke-width="3" stroke-linejoin="round"/>
    <path d="M86 78 l8-16" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".6"/>`,
    lg("st", "#ffd36b", "#f2a541"));

  // mood faces (illustrated, not emoji)
  const face = (bg, mouth, eyes, extra = "") => svg(`<circle cx="100" cy="100" r="80" fill="${bg}"/>
    <circle cx="100" cy="100" r="80" fill="url(#fg)" opacity=".25"/>${eyes}${mouth}${extra}`,
    `<radialGradient id="fg" cx=".35" cy=".3"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>`);
  A.mood_good = face("#9fd8b4", `<path d="M66 112 q34 34 68 0" stroke="#1d4b33" stroke-width="8" fill="none" stroke-linecap="round"/>`,
    `<circle cx="74" cy="84" r="8" fill="#1d4b33"/><circle cx="126" cy="84" r="8" fill="#1d4b33"/>`,
    `<circle cx="58" cy="108" r="9" fill="#f08c7a" opacity=".5"/><circle cx="142" cy="108" r="9" fill="#f08c7a" opacity=".5"/>`);
  A.mood_ok = face("#ffd98a", `<path d="M72 122 q28 10 56 0" stroke="#6b4a00" stroke-width="8" fill="none" stroke-linecap="round"/>`,
    `<circle cx="74" cy="86" r="8" fill="#6b4a00"/><circle cx="126" cy="86" r="8" fill="#6b4a00"/>`);
  A.mood_tired = face("#b9cdf0", `<ellipse cx="100" cy="126" rx="12" ry="9" fill="#26406b"/>`,
    `<path d="M62 88 q12 10 24 0 M114 88 q12 10 24 0" stroke="#26406b" stroke-width="7" fill="none" stroke-linecap="round"/>`,
    `<text x="140" y="56" font-family="Figtree, sans-serif" font-weight="800" font-size="26" fill="#26406b">z</text>`);

  // which picture each word concept / exercise kind uses
  A.byConcept = { water: "water", tea: "tea", food: "food", yes: "yes", no: "no", medicine: "medicine", home: "home",
    sleep: "sleep", pain: "pain", help: "help", name: "name", count: "count", ddk: "ddk", loud: "loud", custom: "custom",
    staple: "food", dish: "food", drink: "tea", mother: "mother", greet: "help" };
  return A;
})();

// Picture for a word: family photo > illustration for its concept > star.
function wordArt(w) {
  if (w.photo) return `<img src="${w.photo}" alt="">`;
  let key = ART.byConcept[w.concept] || (typeof ART[w.concept] === "string" ? w.concept : null);
  if (w.concept === "phrase") key = /call|बुला|ডাক|கூப்|పిలు|ಕರೆ|വിളി|बोलव|બોલાવ|ਬੁਲਾ|ଡାକ/i.test(w.text) ? "call" : "phrase";
  return ART[key || "custom"];
}
