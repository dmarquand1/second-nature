// Word filter for deck names in shared links (0.10.0).
//
// A shared deck's name is the only free text one player can show another, so every name is
// checked when a link is made AND when one is opened (a link can be typed by hand, so the
// check on opening is the one that really protects people). A name that fails is simply
// replaced with a neutral one, such as "Shared deck".
//
// It catches the usual tricks: capitals, accents and look-alike letters (Cyrillic "а"),
// leetspeak (5h1t, @), spaced or dotted letters (f u c k, f.u.c.k), stretched letters
// (fuuuck), invisible characters, letters hidden behind * or #, and web addresses (spam).
//
// Two lists:
//   STRONG: never innocent, so caught anywhere, even inside another word.
//   WHOLE:  only as a whole word (plus endings like -s, -ed, -ing), because they hide inside
//           innocent words: "therapist", "Sussex", "Clitoria" (a plant), "Amanita vaginata".
// Some nature names are rude-looking but fine: "Great tit", "Booby", "Woodcock",
// "Blue-footed boobies", "Bastard toadflax", "Shittah tree", "Oilseed rape", so those words
// are deliberately NOT listed, and ALLOW lists names that contain a listed word.
//
// The lists are stored in ROT13 (each letter moved 13 places) so the file doesn't read as a
// page of swear words. To read or add a word, ROT13 it, e.g. with rot13.com.
const WordFilter = (() => {
  const rot13 = (s) => s.replace(/[a-z]/g, (c) => String.fromCharCode(((c.charCodeAt(0) - 97 + 13) % 26) + 97));
  const words = (s) => s.split(" ").map((w) => rot13(w).replace(/_/g, " "));
  const STRONG = words("shpx phag avttre avttn snttbg jnax gjng fuvg obyybpx pbpxfhpx qvpxurnq oryyraq juber wvmm " +
    "nffubyr nefrubyr qvyqb cravf afsj xvyylbhefrys ovgpu zvys uragnv cnrqbcuvyr crqbcuvyr zbyrfg vaprfg orfgvnyvgl " +
    "jrgonpx enturnq gbjryurnq fxnax evzwbo oybjwbo unaqwbo ohxxnxr betnfz cbea zbgureshpx phzfubg phzfyhg fyhggl xxx uvgyre");
  const WHOLE = words("anmv anmvf ergneq ergneqrq encr encrq encvat encvfg xvxr fcvp puvax cnxv pbba tbbx genaal qlxr " +
    "phz nahf nefr intvan pyvg frk frkl cvff penc ohttre jgs fgsh kkk crqb cnrqb abapr snt sntf ornare cevpx fynt phpx " +
    "obare rerpgvba betl fyhg fyhgf qvpx qvpxf obbof ahqrf");
  // Innocent names that contain a listed word (taken out before checking).
  const ALLOW = words("fphagubecr fuvgnxr fuvggnu cravfgbar cravfrghz fuvvgnxr craavfrghz fjnax bvyfrrq_encr bvy_frrq_encr");
  const BAD_EMOJI = /[\u{1F595}]/u;     // middle finger
  const ENDINGS = ["", "s", "es", "ed", "er", "ers", "ing"];

  // Look-alike letters from other alphabets, and leetspeak.
  const LOOKALIKE = { "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "к": "k",
    "м": "m", "т": "t", "в": "b", "н": "h", "ѕ": "s", "ј": "j", "ԁ": "d", "ɡ": "g", "ı": "i", "ß": "ss", "æ": "ae", "œ": "oe" };
  const LEET = { "0": "o", "1": "i", "2": "z", "3": "e", "4": "a", "5": "s", "6": "g", "7": "t", "8": "b", "9": "g",
    "@": "a", "$": "s", "!": "i", "|": "l", "+": "t", "€": "e", "£": "l", "¡": "i" };

  // Lower case, no accents, no invisible characters, look-alikes swapped for plain letters.
  function plain(text) {
    return String(text || "").normalize("NFKD").replace(/[̀-ͯ]/g, "")
      .replace(/[­​-‏‪-‮⁠-⁤﻿]/g, "")
      .toLowerCase().replace(/./gu, (c) => LOOKALIKE[c] || c);
  }
  // Each way of reading the leetspeak ("1" as i or l, "v" as u, "ph" as f), as words of a-z.
  const dropAllowed = (s) => { for (const a of ALLOW) s = s.split(a).join(" "); return s; };
  function readings(p) {
    p = dropAllowed(p);
    const base = p.replace(/[0-9@$!|+€£¡]/g, (c) => LEET[c]);
    const out = new Set([base, base.replace(/l/g, "i"), p.replace(/[0-9@$!|+€£¡]/g, (c) => (c === "1" ? "l" : LEET[c])),
                         base.replace(/v/g, "u"), base.replace(/ph/g, "f")]);
    return [...out].map((s) => {
      return dropAllowed(s.replace(/[^a-z]+/g, " ")).trim().split(/\s+/).filter(Boolean);
    });
  }
  const collapse = (s) => s.replace(/(.)\1+/g, "$1");            // fuuuck -> fuck
  const strongIn = (s) => STRONG.some((w) => s.includes(w) || (collapse(w).length >= 3 && collapse(s).includes(collapse(w))));
  const wholeIs = (s) => [s, collapse(s)].some((x) => WHOLE.some((w) => ENDINGS.some((e) => x === w + e)));

  // True if the text is fine to show to someone else.
  function isClean(text) {
    const p = plain(text);
    if (BAD_EMOJI.test(p)) return false;
    // Web addresses, e-mail addresses and @handles: spam, not deck names.
    if (/https?:|www\.|\w\.(com|net|org|ru|io|gg|xyz|ly|me|co|uk|tk|cc|link|click)\b|\S@\S|(^|\s)@\w|discord|t\.me\//.test(p)) return false;
    // Letters hidden behind symbols: f*ck, sh#t.
    if (/[a-z][*#%^~_.,'"`-]*[*#%^~][*#%^~_.,'"`-]*[a-z]/.test(p)) return false;
    for (const toks of readings(p)) {
      // Spaced-out letters (f u c k, f.u.c.k, fu ck): join runs of 1-2 letter pieces.
      const runs = [];
      let run = "";
      for (const t of toks) { if (t.length <= 2) run += t; else { if (run.length > 2) runs.push(run); run = ""; } }
      if (run.length > 2) runs.push(run);
      // Two words run together ("mother fucker"), for the longer strong words only.
      const pairs = toks.slice(1).map((t, i) => toks[i] + t);
      for (const t of [...toks, ...runs]) if (strongIn(t) || wholeIs(t)) return false;
      for (const t of pairs) if (STRONG.some((w) => w.length >= 5 && t.includes(w))) return false;
      if (strongIn(toks.join(""))) {
        // Whole text squashed together: only counts if a strong word spans pieces that are
        // mostly short (e.g. "f uck"), not innocent words that happen to meet ("Swan kingfisher").
        if (toks.filter((t) => t.length <= 3).length >= toks.length / 2) return false;
      }
    }
    return true;
  }

  // A name that's safe to show: tidied (no control characters, single spaces, at most
  // 60 characters), or `fallback` if it fails the filter or has no letters at all.
  function safeName(text, fallback = "Shared deck") {
    const t = String(text || "").replace(/[\u0000-\u001f\u007f-\u009f]/g, " ")
      .replace(/[­​-‏‪-‮⁠-⁤﻿]/g, "").replace(/\s+/g, " ").trim().slice(0, 60).trim();
    if (!/\p{L}/u.test(t) || !isClean(t)) return fallback;
    return t;
  }

  return { isClean, safeName };
})();
