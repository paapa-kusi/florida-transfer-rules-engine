/* Question router: free-text student question -> structured query -> deterministic engine -> locked disposition.
 * No model call. Anything the data cannot answer (other colleges/universities/majors, admission odds, other catalog years,
 * unknown courses) is an explicit abstention with a reason, never a guess.
 *   data = { manifest, pairs, reqs }  (the shipped bundle)
 */
(function (root) {
  'use strict';
  const E = root.TPAEngine || (typeof require !== 'undefined' ? require('./engine.js') : null);

  const SENDERS = {
    'santa-fe': /\bsanta\s*fe\b|\bsfc\b|\bsf\b(?!\s+state)/i,
    fscj: /florida\s+state\s+college\s+(at\s+)?jacksonville|\bfscj\b/i,
    broward: /\bbroward\b|\bbc\b/i,
    valencia: /\bvalencia\b/i,
    'miami-dade': /\bmiami[\s-]*dade\b|\bmdc\b/i,
  };
  const DESTS = {
    uf: /\bunivers[a-z]*\s+of\s+florida\b|\buf\b|\bgators?\b|\bwarrington\b|\bbsba\b|\bbaba\b|\bfisher\b|\bcise\b|\bclas\b/i,
    usf: /\bunivers[a-z]*\s+of\s+south\s+florida\b|\busf\b|\bbulls\b|\bsouth\s+florida\b(?!\s+state)/i,
  };
  const OTHER = [
    /\bucf\b|\buniversity\s+of\s+central\s+florida\b/i, /\bfsu\b|\bflorida\s+state\s+univ[a-z]*/i, /\bfiu\b|\bflorida\s+international\b/i,
    /\bfau\b|\bflorida\s+atlantic\b/i, /\bflorida\s+poly(?:technic)?\b/i, /\buwf\b|\bwest\s+florida\b/i, /\bunf\b|\bnorth\s+florida\b/i, /\bfgcu\b|\bgulf\s+coast\b/i,
    /\bfamu\b/i, /\bnew\s+college\b/i, /\bpalm\s+beach\b/i, /\bhillsborough\b|\bhcc\b/i, /\bdaytona\b/i, /\bpasco\b/i, /\bpolk\b/i,
    /\bseminole\s+state\b/i, /\beastern\s+florida\b/i, /\bcollege\s+of\s+central\s+florida\b/i, /\bsouth\s+florida\s+state\b/i,
    /\bst\.?\s*petersburg\b/i, /\bindian\s+river\b/i, /\bpensacola\b/i, /\btallahassee\b/i, /\bnorthwest\s+florida\b/i,
    /\bstate\s+college\s+of\s+florida\b/i, /\blake[\s-]*sumter\b/i, /\bchipola\b/i, /\bflorida\s+gateway\b/i,
    /\bsouthwestern\b/i, /\bflorida\s+keys\b/i, /\bgeorgia\b|\btexas\b|\bohio\b|\bcalifornia\b|\bharvard\b|\bnew\s+york\b|\bpenn\b/i,
    /\bmiami\b(?![\s-]*dade)|\buniv(?:ersity|\.)?\s+of\s+(?!florida\b|south\s+florida\b)[a-z]+/i,
  ];
  const ADMISSION = /\badmit(ted)?\b|\bget(?:ting)?\s+in(?:to)?\b|\bacceptance|\baccept(ed)?\s+(me|into)|\bam\s+i\s+(?:going\s+to\s+)?(?:be\s+)?accepted|\b(?:chances?|odds)\b|\bscholarship|\bfinancial\s+aid|\bgpa\s+(do|to)|\bwhat\s+gpa|\bgpa\b.*\b(enough|competitive|good\s+enough)\b|\b(?:get|gets|getting|be)\s+accepted\b|\bacceptance\s+rate|\bpercent\w*\b[^?.]{0,40}\b(?:accepted|admitted)\b|\b(?:a\s+)?shot\s+(?:at|in|for)\b|\bguarantee|\btuition|\bapplication\s+deadline|\bdeadline|\badmissions?\s+(?:decision|odds|chances?|likel\w+|probab\w+|committee|rate|office)\b|\b(?:will|would|can)\s+(?:i|they|uf|usf)\s+(?:be\s+)?(?:admit\w*|accept\s+me|let\s+me)\b/i;
  const CATALOG_YEAR = /\b(20\d\d)\s*[-–\/]\s*(20)?(\d\d)\b|\b(20\d\d)\s+catalog|\bcatalog\s+year\s+(20\d\d)|\bcatalog\s+from\s+(20\d\d)/i;
  const CURRENT_YEARS = new Set(['2026-27', '2026-2027', '2026/27']);
  const CREDIT = /\bcredits?\b|credit[\s-]*hours?|\bhours?\b|\bunits?\b|\bshortfall\b|\bcredits-wise\b/i;
  const NONTRANSFER = /\b(fafsa|bright\s+futures|housing|dorm|meal\s+plan|parking|scholarships?|financial\s+aid|tuition|merit|stipend|weather|football|tickets?|clubs?|campus\s+life|student\s+life|greek\s+life|fraternit\w+|sorority|dining|intramurals?|orientation|shuttle)\b/i;
  const INPROG = /\b(currently|in progress|in-progress|enrolled|taking|am taking|this (semester|term|fall|spring|summer)|right now|registered|plan to finish|will finish)\b/i;
  const CREDIT_OLD = /\bcredit[\s-]*hours?|\bhow many credits|\bcredits?\b.*\b(short|fewer|less|lose|lost|gap|full|count|four|4|three|3)\b|\bfull\s+credit|\bshort\b|\bshortfall|\bcredit\s+gap|\bfewer\s+credits|\bunits?\b/i;
  const PROGRAMS = [
    ['uf', 'clas-computer-science', /\bclas\b.*\b(comp(uter)?\.?\s*sci|computer|cs)|\b(computer|comp\s*sci|cs)\b.*\bclas\b|liberal\s+arts.*\b(?:computer|comp|cs)\b/i],
    ['uf', 'cise-computer-science', /\bcise\b|computer\s+(and|&)\s+information|\bcomputer\s+science\b(?!.*\bclas\b)|\bcs\s+(major|degree)|\bcs\b(?!\w)|\bcomp(uter)?\.?\s*sci(ence)?\b(?!.*\bclas\b)/i],
    ['uf', 'clas-biology-bs', /\bbio(logy)?\b.*\bb\.?s\b|\bb\.?s\b.*\bbio(logy)?\b/i],
    ['uf', 'clas-biology-ba', /\bbio(logy)?\b.*\bb\.?a\b|\bb\.?a\b.*\bbio(logy)?\b/i],
    ['uf', 'clas-biology-bs', /\bbio(logy)?\b/i],
    ['uf', 'warrington-business', /\bwarrington\b|\bbusiness\b|\bbsba\b|\bbaba\b|(?<!principles of |intro to |introduction to |financial |managerial |cost )\baccounting\b|\bfinance\b|\bmarketing\b|\bmanagement\b|\binformation\s+systems\b/i],
  ];
  const USF_PROGRAMS = [
    ['accounting', /(?<!principles of |intro to |introduction to |financial |managerial |cost )\baccount(ing|ancy)\b/i], ['finance', /\bfinance\b/i],
    ['computer-science', /\bcomp(uter)?\.?\s*sci(ence)?\b|\bcs\b/i], ['biology', /\bbio(logy)?\b/i],
  ];
  // Majors the product does not cover. A word only counts when it is named as the GOAL ("for UF engineering", "nursing major",
  // "major in zoology", "mechanical engineering at UF"), never when it is just part of a course title ("chem for health sciences",
  // "IT Project Management", "Consumer Economics").
  const UNS_WORDS = 'nursing|fisher|engineering|mechanical|electrical|civil|psychology|pre[\\s-]*med|medicine|law|education|teaching|criminology|criminal justice|architecture|music|art|nutrition|chemistry|physics|math(?:ematics)?|data science|cybersecurity|information technology|health(?: sciences?)?|pharmacy|public health|journalism|communications?|political science|sociology|history|english|microbiology|biomedical(?: sciences?)?|neuroscience|biochem\\w*|biotech\\w*|economics|supply\\s+chain|real\\s+estate|hospitality|entrepreneurship|zoology|botany|ecology|genetics|geology|astronomy|statistics|analytics|business\\s+analytics|artificial\\s+intelligence|cell\\s+and\\s+molecular|molecular|kinesiology|forensic\\w*|marine|environmental|anthropology|linguistics|philosophy|religion|theatre|theater|dance|sports?\\s+management|film|physical\\s+therapy|veterinary|dentistry|dental';
  const UNS = '(?:(?!(?:statistics|math(?:ematics)?|economics|english|genetics)\\s+(?:prereq\\w*|prerequisites?|requirements?|courses?|classes?|credits?)\\b)(?:' + UNS_WORDS + '))(?:\\s+(?:and\\s+\\w+\\s+)?(?:biology|sciences?|studies|engineering))?';
  const GOAL_CTX = new RegExp([
    '\\b(?:uf|usf|bulls|gators?)\\b(?:[\'\u2019]s)?\\s+(?:(?:the|a|an|its|college|school|of)\\s+){0,3}(?:\\w+\\s+){0,1}?' + UNS + '\\b',
    '\\b' + UNS + '\\s+(?:major|degree|program|prereq\\w*|prerequisites?|school|college|bs|ba|b\\.s\\.?|b\\.a\\.?)\\b',
    '\\b(?:major(?:ing)?|degree|study(?:ing)?|pursu\\w+|become|be)\\s+(?:in\\s+|an?\\s+|the\\s+)?' + UNS + '\\b',
    '\\b' + UNS + '\\b\\s+(?:\\w+\\s+){0,2}(?:at|for|into)\\s+(?:the\\s+)?(?:uf|usf|university)\\b',
    // "my major is nursing", "intended major: mechanical engineering"
    '\\b(?:major|degree|program)\\s*(?:is|will\\s+be|would\\s+be|:|=)\\s*(?:in\\s+|an?\\s+|the\\s+|b\\.?s\\.?\\s+in\\s+)?' + UNS + '\\b',
  ].join('|'), 'i');
  const GOAL_MAJOR_USF = /(?:\b(?:usf|bulls)\b\s+(?:(?:the|a)\s+)?|\b(?:for|into|toward|towards)\s+(?:the\s+)?)(?:marketing|management|information\s+systems)\b|\b(?:marketing|management|information\s+systems)\s+(?:major|program|degree)\b/i;
  const CODE = /\b([A-Za-z]{3})[\s\-\/]?(\d{3,4}[A-Za-z]?)\b|\b(econ)(?:omics)?[\s-]?(\d{4}[A-Za-z]?)\b/gi;
  const NOT_PREFIX = new Set(['UCF', 'USF', 'FSU', 'FIU', 'FAU', 'UWF', 'UNF', 'FAMU', 'GPA', 'SAT', 'ACT', 'CLEP', 'AICE', 'FAFSA', 'NOT', 'AND', 'THE', 'FOR', 'WAS', 'GOT', 'HAS', 'DID', 'ARE', 'YOU', 'ALL', 'BUT', 'NOW', 'OUT', 'ANY', 'HAD', 'NOR', 'YET', 'OFF', 'ONLY']);

  const norm = (s) => String(s).toUpperCase().replace(/[^A-Z0-9]/g, '');

  function extractCourses(text) {
    const found = [];
    let m;
    const re = new RegExp(CODE.source, 'gi');
    while ((m = re.exec(text))) {
      const prefix = (m[1] || 'ECO').toUpperCase(); // "econ 2013" -> ECO 2013
      const num = (m[2] || m[4]).toUpperCase();
      if (NOT_PREFIX.has(prefix)) continue;
      found.push({ code: prefix + num, index: m.index, end: re.lastIndex });
      // "ACG 2001 and 2011" / "ACG 2001 & 2011" / "ACG 2001, 2011" / "MAC2311/2312": bare numbers inherit the prefix
      const tail = /^\s*(?:,|&|\+|\/|and)\s*(\d{4}[A-Za-z]?)\b/i;
      let rest = text.slice(re.lastIndex);
      let t = tail.exec(rest);
      let offset = re.lastIndex;
      while (t) {
        found.push({ code: prefix + t[1].toUpperCase(), index: offset + t.index, end: offset + t[0].length, inherited: true });
        offset += t[0].length;
        rest = text.slice(offset);
        t = tail.exec(rest);
      }
      re.lastIndex = offset;
      // "PHY 2048 w/ lab", "BSC 2010 with lab": the lab section of the same course (not "no lab", "without lab", "not the lab")
      const lab = /^\s*[(,]?\s*(?:with|w\/|\+|and|plus)\s+(?:the\s+|its\s+)?lab\b/i.exec(text.slice(offset));
      const base = found[found.length - 1];
      if (lab && /^[A-Z]{3}\d{4}$/.test(base.code)) found.push({ code: base.code + 'L', index: offset, end: offset + lab[0].length, inherited: true });
    }
    // "ACG 2011 only, not 2001" / "(didn't take 2011)": a bare number after a negation inherits the nearest earlier prefix
    const bare = /\b(?:not|no|never|without|n['\u2019]t)\s+(?:(?:take|taken|took|register(?:ed)?|signed?\s+up|enroll(?:ed)?)\s+)?(?:for\s+|in\s+)?(\d{4}[A-Za-z]?)\b/gi;
    let b;
    while ((b = bare.exec(text))) {
      const at = b.index + b[0].length - b[1].length;
      if (found.some((f) => f.index <= at && at < f.end)) continue;
      const prev = found.filter((f) => f.index < at).pop();
      if (prev) found.push({ code: prev.code.slice(0, 3) + b[1].toUpperCase(), index: at, end: at + b[1].length, inherited: true });
    }
    return found.sort((x, y) => x.index - y.index);
  }

  function mentions(text) {
    const out = { senders: [], dests: [], other: [] };
    const at = Object.entries(SENDERS).map(([k, re]) => [k, text.search(re)]).filter(([, i]) => i >= 0).sort((a, b) => a[1] - b[1]);
    out.senders = at.map(([k]) => k);
    // "I took classes at FSCJ, Valencia AND Broward, but this one's the Broward one" / "mine is Valencia": the named one comes first
    for (const [k, re] of Object.entries(SENDERS)) {
      if (new RegExp('\\bthe\\s+(?:' + re.source + ')\\s+one\\b|\\bmine\\s+is\\s+(?:the\\s+)?(?:' + re.source + ')', 'i').test(text)) out.senders = [k, ...out.senders.filter((x) => x !== k)];
    } // earliest mention first: "valencia ... (fscj has one, mine is valencia)" -> valencia
    const dtext = text.replace(/\b(?:not|instead\s+of|rather\s+than|nor)\s+(?:the\s+)?(?:uf|usf|university\s+of\s+(?:south\s+)?florida)\b/gi, ' ');
    for (const [k, re] of Object.entries(DESTS)) if (re.test(dtext)) out.dests.push(k);
    for (const re of OTHER) {
      const m = re.exec(text);
      if (m) out.other.push({ text: m[0], index: m.index, role: roleOf(text, m.index) });
    }
    return out;
  }
  /** "...counts for UF business, but what does it transfer as at USF?" -> the destination named last is the one asked about. */
  function lastDest(text, dests) {
    return dests.map((k) => [k, Math.max(...[...text.matchAll(new RegExp(DESTS[k].source, 'gi'))].map((x) => x.index))]).sort((a, b) => b[1] - a[1])[0][0];
  }
  function roleOf(text, index) {
    const before = text.slice(Math.max(0, index - 28), index).toLowerCase();
    // "I go to Hillsborough CC", "I attend ...": where the student is, not where they want to transfer
    if (/\b(?:go|goes|going|went|attend\w*|enrolled\s+at|study\w*\s+at)\s+(?:to\s+|at\s+)?$/.test(before)) return 'sender';
    // "USF finance and FSU finance", "USF vs UCF": an institution coordinated with a destination is a destination
    if (/\b(?:usf|uf|ufl|south\s+florida|gators|bulls)\b[^.?;]{0,30}\b(?:and|or|vs\.?|versus|&|\/)\s+(?:(?:at|to)\s+)?(?:the\s+)?$/i.test(text.slice(Math.max(0, index - 45), index))) return 'dest';
    if (/\b(to|into|toward|towards|for)\s+(the\s+)?$/.test(before) || /\bapply\s+to\s+$/.test(before) || /(?:\u2192|->|=>)\s*$/.test(before)) return 'dest';
    return 'sender';
  }

  const DONE_CUE = /\b(did|finished|completed|passed|took|taken|done|earned|got an? [a-c]|i've got|have)\b/gi;
  const PEND_CUE = /\b(not\s+(?:done|finished|complete[d]?)\s+(?:yet\s+)?(?:with\s+)?|midway(?:\s+through)?|halfway(?:\s+through)?|in\s+the\s+middle\s+of|working\s+on|still\s+taking|IP|finishing|i['’]?m\s+in|now|doing|mid[\s-]*(semester|term)|finals?\b(?!\s+(?:grade|mark|score|result))|currently|in progress|in-progress|enrolled|taking|am taking|this (?:semester|term|fall|spring|summer)|right now|(?<!not\s)(?<!n't\s)(?<!never\s)registered|plan to finish|will finish|haven't finished)\b/gi;

  /** Status of each course = the nearest cue before it in the same sentence (or just after it if none before). */
  function inferStatuses(text, courses) {
    const gradeOk = (g) => g !== 'C-';
    const cues = [];
    for (const [re, status] of [[DONE_CUE, 'completed'], [PEND_CUE, 'in_progress']]) {
      let m;
      const r = new RegExp(re.source, 'gi');
      while ((m = r.exec(text))) cues.push({ at: m.index, end: r.lastIndex, status });
    }
    cues.sort((a, b) => a.at - b.at);
    const out = courses.map((c) => {
      const sentStart = Math.max(text.lastIndexOf('.', c.index), text.lastIndexOf('?', c.index), text.lastIndexOf('!', c.index), text.lastIndexOf(';', c.index), text.lastIndexOf('\n', c.index)) + 1;
      // transcript grades right after the code ("ACG 2011 W", "MAC 2311 = F", "STA 2023: C-", "(IP)"); upper-case so "a" the article never counts
      let gradeM = /^\s*(?:[:=\-\u2013\u2014(\[]|grade\s+(?:of\s+)?|got\s+an?\s+)?\s*([ABCD][+-]?|F|WF|WP|W|IP|S|U)(?![A-Za-z0-9#+&\/])(?!-?[a-z])(?!\s*&)/.exec(text.slice(c.end, c.end + 18));
      if (!gradeM) { const lb = /^\s*[(\[]\s*([abcdfwsu][+-]?|wf|wp|ip)\s*[)\]]/i.exec(text.slice(c.end, c.end + 10)); if (lb) gradeM = [lb[0], lb[1].toUpperCase()]; }
      // a grade in brackets must be closed right after it: "(B)" is a grade, "(C programming)" is not
      if (gradeM && /[(\[]/.test(gradeM[0].replace(gradeM[1], '')) && !/^\s*[)\]]/.test(text.slice(c.end + gradeM[0].length, c.end + gradeM[0].length + 3))) gradeM = null;
      const nextIdx = courses.reduce((m, o) => (o.index >= c.end && o.index < m ? o.index : m), Math.min(text.length, c.end + 60));
      const seg = text.slice(c.end, nextIdx); // this course's own stretch of text, up to the next course
      if (/\(\s*(?:withdrawn|dropped|failed|audited|incomplete|no\s+credit)\s*\)|[:(]\s*incomplete\b|\bgrade\s+(?:of\s+)?incomplete\b/i.test(seg.split(/[?!]|\.(?:\s|$)/)[0])) return { code: c.code, status: 'not_taken' };
      if (/^\s*[(,]?\s*(?:withdr[ae]w\w*|dropped|failed|flunked)\b/i.test(seg)) return { code: c.code, status: /\bretak\w*\s+(?:it\s+)?(?:now|this|currently|right\s+now)/i.test(seg) ? 'in_progress' : 'not_taken' };
      { const dw = /\b(?:done|finished|got|earned)\s+(?:w\/|with)\s+(?:an?\s+)?([ABC][+-]?)(?![A-Za-z0-9])/i.exec(seg); if (dw) return { code: c.code, status: 'completed', grade: dw[1].toUpperCase() }; }
      // a grade stated before the course: "a D in the BSC 2010L lab", "got a B in BSC 2010"
      if (!gradeM) {
        const w0 = Math.max(sentStart, c.index - 14);
        const pre = /(?:^|[\s(])([ABCDF][+-]?)\s+(?:in|for|on)\s+(?:the\s+)?$/.exec(text.slice(w0, c.index));
        if (pre && !HYPO.test(text.slice(Math.max(0, w0 + pre.index - 40), w0 + pre.index))) gradeM = [pre[0], pre[1]];
      }
      // or after it in the same stretch: "... at Santa Fe and got a D", "my grade was a C" ("a B in X" belongs to X)
      if (!gradeM) {
        const post = /\b(?:[Gg]ot|[Ee]arned|[Rr]eceived|[Ww]ith|[Mm]ade|[Gg]rade\s+(?:was|is|of))\s+(?:an?\s+)?([ABCDF][+-]?)(?![A-Za-z0-9#+&\/])(?!\s+(?:in|for|on)\s)/.exec(seg.split(/[?!]|\.(?:\s|$)/)[0]);
        if (post) gradeM = [post[0], post[1]];
      }
      if (gradeM) {
        const g = gradeM[1];
        if (g === 'IP') return { code: c.code, status: 'in_progress' };
        if (/^(W|WF|WP|F|U|D[+-]?|C-)$/.test(g)) {
          // "F first attempt then B on the retake": the later grade stands
          const later = /\b(?:then|retook|retaken|second\s+(?:try|attempt)|on\s+the\s+retake|after\s+(?:the\s+)?retake)\b[^.;\n]{0,30}?\b([ABC][+-]?)(?![A-Za-z0-9])/.exec(seg);
          if (later && gradeOk(later[1])) return { code: c.code, status: 'completed', grade: later[1] };
          const retakeNow = /\bretak\w*\s+(?:it\s+)?(?:now|this|currently|right\s+now)/i.test(seg);
          return { code: c.code, status: retakeNow ? 'in_progress' : 'not_taken', grade: retakeNow ? undefined : g };
        }
        return { code: c.code, status: 'completed', grade: g };
      }
      // "withdrew from PHY 2053C", "dropped MAC 2313", "failed STA 2023"
      if (/\b(?:withdr[ae]w\w*|dropped|failed|flunked|w\/d|audited)\b[^.;,\n\d]{0,24}$/i.test(text.slice(Math.max(sentStart, c.index - 40), c.index))) {
        return { code: c.code, status: /\bretak\w*\s+(?:it\s+)?(?:now|this|currently|right\s+now)/i.test(seg) ? 'in_progress' : 'not_taken' };
      }
      // "ACG 2071 (W)" / "ECO 2023 = W" handled above; "retaking now" without a grade
      if (/^[^.;\n]{0,12}\bretak\w*\s+(?:it\s+)?(?:now|this|currently|right\s+now)/i.test(seg)) return { code: c.code, status: 'in_progress' };
      const claimed = (q) => !/^i(?:['\u2019]m|\s+am)\b/i.test(text.slice(q.at, q.end)) && courses.some((o) => o !== c && o.end <= q.at && o.index < c.index && q.at - o.end <= 22 && !/[,;]/.test(text.slice(o.end, q.at).replace(/[A-Za-z ]/g, '')) && /^[A-Za-z0-9\s]*$/.test(text.slice(o.end, q.at)));
      const before = cues.filter((q) => q.end <= c.index && q.at >= sentStart && !claimed(q)).pop();
      // a cue glued to the course ("ECO 2023 in progress", "CHM 2045 (done)") belongs to it; otherwise the nearest cue before it
      // in the clause does; a cue further after it is only a fallback
      const attached = cues.find((q) => q.at >= c.end && /^\s*[)\]]?\s*[(,\u2013\u2014:-]?\s*(?:is|are|was|were)?\s*$/i.test(text.slice(c.end, q.at)));
      const later = cues.find((q) => q.at >= c.end && q.at - c.end <= 40 && !courses.some((o) => o !== c && o.index >= c.end && o.index < q.at) && !/[.;?!]/.test(text.slice(c.end, q.at)));
      // "ECO 2013 + STA 2023 enrolled this term": a cue after a list of courses applies to the whole list
      const listLater = cues.find((q) => q.at >= c.end && q.at - c.end <= 60 && text.slice(c.end, q.at).replace(new RegExp(CODE.source, 'gi'), ' ').replace(/\b(?:and|&|\+|,|\/)\b|[&+,\/\s]/gi, '').length === 0);
      const bothM = /^(?:\s*(?:,|and|&|\+)\s*(?:[A-Z]{3}\s*)?\d{3,4}[A-Z]?)+\s*,?\s*(?:both|all|each)\s+(?:are\s+|is\s+)?(in[\s-]progress|currently|midway)/i.exec(text.slice(c.end, c.end + 70));
      if (bothM) return { code: c.code, status: 'in_progress' };
      const hit = attached || before || listLater || later;
      // negation right before the course: "did NOT take ACG 2001", "haven't taken trig (MAC 1114)", "not 2001" -> not taken
      // (but "not done yet", "haven't finished" still mean in progress)
      // "ECO 2013 - not yet" / "ACG 2011 (not taken)": a negation right after the code
      if (/^\s*[-\u2013\u2014:,(]*\s*(?:not\s+(?:yet|taken|started)|haven[\u2019']?t\s+(?:taken|started)|n\/a)/i.test(text.slice(c.end, c.end + 20)) && !/^\s*[-\u2013\u2014:,(]*\s*not\s+(?:done|finish|complete)/i.test(text.slice(c.end, c.end + 20))) return { code: c.code, status: 'not_taken' };
      const clause = text.slice(sentStart, c.index);
      const negs = [...clause.matchAll(/\b(?:did\s*n[o'\u2019]t|didn[\u2019']t|does\s*n[o'\u2019]t|haven[\u2019']?t|hasn[\u2019']?t|have\s+not|has\s+not|did\s+not|never|without|not|no|skipped|waived)\b/gi)];
      const neg = negs.pop();
      if (neg) {
        const gap = clause.slice(neg.index + neg[0].length);
        if ((gap.length <= 22 || (gap.length <= 34 && /^\s*(?:registered|signed\s+up|enrolled|take|taken|took|done|did|do|attempted)\b/i.test(gap) && !/\b(?:but|and|then|so|because)\b/i.test(gap))) && !/\d{3}|[;.?!,)]/.test(gap)) {
          const pending = /\bnot\s+(?:done|finished|complete)/i.test(text.slice(neg.index, c.end + 20)) || (/haven|have\s+not|hasn|has\s+not/i.test(neg[0]) && /finish|complet/i.test(gap));
          return { code: c.code, status: pending ? 'in_progress' : 'not_taken' };
        }
      }
      return { code: c.code, status: hit && hit.status === 'in_progress' ? 'in_progress' : 'completed' };
    });
    return assignGrades(text, courses, out);
  }

  /**
   * Grades stated anywhere in the sentence, not just next to the code: "a C in my MAC 2311 class", "... at FSCJ last fall and got a D",
   * "BSC 2010 and BSC 2010L ... got a D", "(d)", pass/fail. A grade that is only a requirement or a wish ("need a B in", "if I get a C in")
   * is not a result. Where one course carries several grades the last one stands (a retake).
   */
  const FAILING = /^(?:W|WF|WP|F|U|I|D[+-]?|C-)$/;
  const HYPO = /\b(?:need\w*|requir\w*|minimum|min\.?|at\s+least|must|should|want\w*|if|would|will|aim\w*|goal|hope|hoping|expect\w*|predict\w*|project\w*|might|could|ask(?:ing)?\s+for|looking\s+for|so\s+i\s+can\s+get)\b[^.?!;]{0,22}$/i;
  function assignGrades(text, courses, out) {
    const tokens = [];
    const add = (at, end, grade, paren, near) => { if (!HYPO.test(text.slice(Math.max(0, at - 40), at))) tokens.push({ at, end, grade, paren, near }); };
    for (const m of text.matchAll(/\b(?:an?|grade(?:\s+(?:of|was|is))?|was|is|got|earned|received|with|made|w\/|both|all|each)\s+(?:an?\s+)?(WF|WP|[ABCDFWSUP][+-]?)(?![A-Za-z0-9#+&\/'\u2019])(?!-[a-z])(?!\s*&)/g)) add(m.index, m.index + m[0].length, m[1]);
    // lower-case grades typed in a hurry: "got a c", "earned a d", "grade was c+" (only after a grade verb and before the end of the thought)
    for (const m of text.matchAll(/\b(?:got|earned|received|made|with|had|grade\s+(?:of|was|is)|was|is|ended\s+with|finished\s+with)\s+(?:an?\s+)?([a-df][+-]?)(?=\s*(?:[.,;?!)]|$)|\s+(?:in|for|on|at|and|but|then|so|does|do|is|will|can|from|last|this|how)\b)/gi)) add(m.index, m.index + m[0].length, m[1].toUpperCase());
    // a grade that opens the sentence: "C+ in Valencia MAC 2311: does that ...", "C was my grade in MAC 2311"
    for (const m of text.matchAll(/(?:^|[.?!;\n]\s*)([ABCDF][+-]?)(?=\s+(?:in|for|on)\s)/g)) add(m.index + m[0].length - m[1].length, m.index + m[0].length, m[1]);
    for (const m of text.matchAll(/(?:^|[.?!;,\n]\s*)([ABCDF][+-]?)\s+(?:was|is)\s+my\s+(?:final\s+)?grade/g)) add(m.index, m.index + m[0].length, m[1]);
    // "MAC 2311 at Santa Fe: D+." / "MAC 2311 = F": a colon or equals sign then the grade, ending the thought
    for (const m of text.matchAll(/[:=]\s*(WF|WP|[ABCDFWSUPI][+-]?)(?=\s*(?:[.?!;,)]|$|\s+(?:and|but|then|does|do|is|will|can|for|did)\b))/gi)) add(m.index, m.index + m[0].length, m[1].toUpperCase(), false, true);
    for (const m of text.matchAll(/\(\s*([A-Za-z][+-]?|wf|wp)\s*\)/g)) {
      const g = m[1].toUpperCase();
      if (!/^(?:WF|WP|[ABCDFWSUPI][+-]?)$/.test(g)) continue;
      // a lowercase letter in parentheses is a grade only when it follows a course code ("ACG 2021 (d)"), not a list label
      if (m[1] === m[1].toLowerCase() && !courses.some((c) => c.end <= m.index && m.index - c.end <= 2)) continue;
      add(m.index, m.index + m[0].length, g, true);
    }
    // a percentage or grade-point number has no letter value either: "got an 85 in", "a 3.0 in", "82%"
    for (const m of text.matchAll(/\b(?:got|earned|received|scored|with|made|had)\s+(?:an?\s+)?(?:\d{2,3}\s*%|\d{2,3}(?=\s+(?:in|for|on)\s)|\d\.\d{1,2}(?=\s+(?:in|for|on)\s))/gi)) add(m.index, m.index + m[0].length, 'P');
    for (const m of text.matchAll(/\b(?:pass\s*[\/-]\s*fail|P\/F|S\/U|satisfactory|credit\s*\/\s*no\s+credit|pass\/no\s*pass)\b/gi)) add(m.index, m.index + m[0].length, 'P');
    tokens.sort((a, b) => a.at - b.at);
    const best = new Map(); // course index -> {grade, at}
    const bounds = (i) => { // sentence around position i
      let a = i, b = i;
      const brk = (k) => /[.?!;\n]/.test(text[k]) && !(text[k] === '.' && /\d/.test(text[k - 1] || '') && /\d/.test(text[k + 1] || '')); // "3.0" is not a sentence end
      while (a > 0 && !brk(a - 1)) a -= 1;
      while (b < text.length && !brk(b)) b += 1;
      return [a, b];
    };
    let prev = -1;
    for (const t of tokens) {
      const [sa, sb] = bounds(t.at);
      if (prev < sa) prev = sa;
      const targets = [];
      const fwd = new RegExp('^\\s+(?:in|for|on' + (t.paren ? '|from|of' : '') + ')\\s+').exec(text.slice(t.end, sb));
      if (fwd) {
        const head = courses.findIndex((c) => c.index >= t.end + fwd[0].length - 1 && c.index < sb && !/[,;]/.test(text.slice(t.end + fwd[0].length, c.index)) && c.index - t.end <= 48
          && !courses.some((o) => o.index >= t.end && o.index < c.index));
        if (head >= 0) {
          targets.push(head);
          // "a D in BSC 2010 and BSC 2010L"
          for (let j = head + 1; j < courses.length; j += 1) {
            if (/^\s*(?:,\s*)?(?:and|&|\+|\/|,)\s*$/.test(text.slice(courses[j - 1].end, courses[j].index)) && courses[j].index < sb) targets.push(j); else break;
          }
        }
      }
      if (!targets.length && t.paren) {
        // "(W)" belongs to the code it follows, not to every course earlier in the sentence
        const i = courses.findIndex((c) => c.end <= t.at && t.at - c.end <= 2);
        if (i >= 0) targets.push(i);
      } else if (!targets.length && t.near) {
        // "BSC 2010 done but BSC 2010L = W": the grade after a colon or equals sign belongs to the nearest code (and codes joined to it by "and")
        let i = -1;
        courses.forEach((c, k) => { if (c.end <= t.at && c.index >= sa) i = k; });
        while (i >= 0) {
          targets.push(i);
          if (i > 0 && courses[i - 1].index >= sa && /^\s*(?:,\s*)?(?:and|&|\+|\/|,)\s*$/.test(text.slice(courses[i - 1].end, courses[i].index))) i -= 1; else break;
        }
      } else if (!targets.length) {
        courses.forEach((c, i) => { if (c.end <= t.at && c.index >= prev && c.index >= sa) targets.push(i); });
      }
      for (const i of targets) { const o = best.get(i); if (!o || t.at >= o.at) best.set(i, { grade: t.grade, at: t.at }); }
      prev = t.end;
    }
    return out.map((r, i) => {
      const b = best.get(i);
      if (!b || r.grade) return r;
      if (r.status === 'in_progress') return r;
      if (FAILING.test(b.grade)) return { code: r.code, status: 'not_taken', grade: b.grade };
      if (r.status === 'not_taken') return r;
      return { code: r.code, status: 'completed', grade: b.grade };
    });
  }

  function pickProgram(text, dest) {
    text = text.replace(/\(?\bnot\s+(?:the\s+)?b\.?[as]\b\)?/gi, ' ').replace(/\(\s*not\s+[^)]{1,25}\)/gi, ' ');
    const goal = GOAL_CTX.exec(text) || (dest === 'usf' ? GOAL_MAJOR_USF.exec(text) : null);
    if (goal) {
      const rest = text.replace(new RegExp(GOAL_CTX.source, 'gi'), ' ');
      if (!/computer\s+science|\bcs\b|\bbio(logy)?\b|business|accounting|finance/i.test(rest) || /analytics|marketing|management|information\s+systems/i.test(goal[0])) return { unsupported: true };
    }
    if (dest === 'usf') {
      const hit = USF_PROGRAMS.find(([, re]) => re.test(text));
      return hit ? { program: hit[0] } : { program: null };
    }
    const hit = PROGRAMS.find(([d, , re]) => d === dest && re.test(text));
    if (hit) return { program: hit[1] };
    return { program: null };
  }

  function abstain(reason, extra) {
    return Object.assign({ disposition: 'abstain', abstain_reason: reason, origin: null, destination: null, program: null, courses: [], targets: [], missing: [], credit_delta: null, requirements: null }, extra || {});
  }

  function parse(text) {
    const m = mentions(text);
    const courses = extractCourses(text);
    const sender = m.senders[0] || null;
    const dest = m.dests.length === 1 ? m.dests[0] : (m.dests.length > 1 && m.senders.length ? lastDest(text, m.dests) : null);
    const bad = m.other;
    const year = CATALOG_YEAR.exec(text);
    // any explicit year/date other than the shipped 2026-2027 data. A bare 4-digit number is a year only when it reads as one
    // (dates, "in 2019", "fall 2019", "2019 catalog"); otherwise it may be a course number ("ACG 2001, not 2011").
    const yearsFound = [];
    for (const [re, g] of [[/\b(19\d\d|20\d\d)(?=[-\/]\d\d(?!\d)|[-\/](?:19|20)\d\d(?![\dA-Za-z]))/g, 1], [/\b\d{1,2}\/\d{1,2}\/(19\d\d|20\d\d)\b/g, 1],
      [/\b(?:in|since|by|from|before|after|during|until|through|as of|back in|around|class of|catalog|term|fall|spring|summer|winter|semester|year|started|start|began|graduating|entered|applied|using|under|per|according\s+to)\s+(?:(?:is|was|of|the|in)\s+)*(19\d\d|20\d\d)\b/gi, 1],
      [/\b(19\d\d|20\d\d)\s+(?:(?:uf|usf|ufl)\s+)?(?:catalog|bulletin|handbook|version|guide|plan|degree\s+(?:map|audit|plan)|term|semester|edition|fall|spring|summer|school\s+year|academic\s+year|rules|requirements)\b/gi, 1]]) {
      let y;
      while ((y = re.exec(text))) yearsFound.push(Number(y[g]));
    }
    for (const y of text.matchAll(/['\u2019](\d\d)\b/g)) yearsFound.push(2000 + Number(y[1])); // "spring '19"
    for (const y of text.matchAll(/\b(\d\d)\s*[-\u2013\/]\s*(\d\d)\b/g)) { // "24-25" academic years
      const a = Number(y[1]), b = Number(y[2]);
      if (b === (a + 1) % 100 && a >= 5 && a <= 40) yearsFound.push(2000 + a);
    }
    for (const y of text.matchAll(/\bbetween\s+(19\d\d|20\d\d)\s+and\s+(19\d\d|20\d\d)\b/gi)) yearsFound.push(Number(y[1]), Number(y[2]));
    // a term belongs to the catalog that starts in the fall: fall 2026 / spring 2027 / summer 2027 = 2026-27; anything else is another catalog
    let termBad = false;
    for (const t of text.matchAll(/\b(fall|autumn|spring|summer|winter)\s+(?:term\s+|semester\s+|of\s+)?(?:(?:'|\u2019)(\d\d)|(20\d\d)|(\d\d))\b(?!\s*(?:credits?|hours?|students?|classes|courses|weeks|%))/gi)) {
      const yr = t[3] ? Number(t[3]) : 2000 + Number(t[2] || t[4]);
      const start = /^(fall|autumn)$/i.test(t[1]) ? yr : yr - 1;
      if (start !== 2026) termBad = true;
    }
    // "AY 2027" / "AY27" alone does not say which fall it starts in, and fiscal years are not catalog years: only "AY 2026-27" is the shipped year
    for (const y of text.matchAll(/\bAY\s?'?((?:20)?\d\d)(?:\s*[-\u2013\/]\s*((?:20)?\d\d))?\b/gi)) {
      const n = (v) => (v.length === 2 ? 2000 + Number(v) : Number(v));
      if (!(y[2] && n(y[1]) === 2026 && n(y[2]) === 2027)) termBad = true;
    }
    if (/\bFY\s?'?(?:20)?\d\d\b|\bfiscal\s+year\b/i.test(text)) termBad = true;
    // Generic guard: only the 2026-27 catalog data ships. Any catalog / bulletin / handbook / version reference that is
    // qualified as older or newer, or sits next to another year, is a different edition the data does not hold.
    const DOC = '(?:catalog(?:ue)?|bulletin|handbook|version|edition|guide|degree\\s+(?:sheet|map|audit|plan)|curriculum|rules|requirements|sheet)';
    const oldDoc = new RegExp('\\b(?:old(?:er)?|previous|prior|earlier|former|outdated|archived|original|last\\s+(?:academic\\s+)?year[\'\u2019]?s|next\\s+year[\'\u2019]?s|upcoming|future)\\s+(?:(?:uf|usf|college|student|academic)\\s+){0,2}' + DOC + '\\b', 'i').test(text);
    // a number inside a code is a course number only if that exact code exists in the shipped data ("Use 2021", "Mar 2022", "degree map 2021" are not course codes)
    const spans = extractCourses(text).filter((c) => !KNOWN || KNOWN.has(c.code) || KNOWN.has(c.code.replace(/[A-Z]$/, ''))).map((c) => [c.index, c.end]);
    const docRe = new RegExp('\\b' + DOC + '\\b|\\b(?:dated|printed|published)\\b', 'i');
    let datedDoc = false;
    for (const y of text.matchAll(/(?<![$\d])\b(19[5-9]\d|20[0-4]\d)\b(?![\s-]*level)/g)) {
      if (spans.some(([a, b]) => y.index >= a && y.index < b)) continue; // a course number, not a year
      const n = Number(y[1]);
      const near = text.slice(Math.max(0, y.index - 40), y.index + 44).split(/[.?!;](?:\s|$)/);
      if (!near.some((part) => part.includes(y[1]) && docRe.test(part))) continue;
      // 2027 is spring/summer of the shipped year, but "the 2027 catalog" is the next edition
      const nextEdition = n === 2027 && !/2026\s*[-\u2013\/]\s*(?:20)?27/.test(text)
        && new RegExp('(?<!(?:spring|summer)\\s)\\b2027\\s+(?:\\w+\\s+){0,3}' + DOC + '|\\b' + DOC + '\\s+(?:\\w+\\s+){0,2}?(?<!(?:spring|summer)\\s)2027\\b', 'i').test(text);
      if (n < 2026 || n > 2027 || nextEdition) datedDoc = true;
    }
    const otherYear = oldDoc || datedDoc || termBad || (!extractCourses(text).length && /\b(?:\d+|one|two|three|four|five|few|couple\s+of|several)\s+(?:years?|semesters?|terms?)\s+ago\b|\blast\s+year\b/i.test(text)) ||
      /\bnext\s+(?:year|fall|academic\s+year)\b/i.test(text) ||
      new RegExp('\\b' + DOC + '\\b[^.?!;]{0,30}\\b(?:last\\s+year|(?:\\d+|a|one|two|three|four|five|several|few)\\s+years?\\s+(?:ago|back))\\b|\\b(?:last\\s+year|(?:\\d+|a|one|two|three|four|five|several|few)\\s+years?\\s+(?:ago|back))\\b[^.?!;]{0,30}\\b' + DOC + '\\b', 'i').test(text) || yearsFound.some((y) => y < 2026 || y > 2027) ||
      /\b(?:back\s+then|(?:before|prior\s+to|until)\s+(?:they|it|the\s+(?:rules|requirements|policy)|that)\s+chang\w+|(?:used\s+to\s+(?:be|require|need)|have\s+since\s+changed|has\s+since\s+changed)|old(?:er)?\s+catalog|previous\s+catalog|prior\s+catalog|last\s+year'?s\s+(?:catalog|rules)|at\s+the\s+time\s+i|when\s+i\s+(?:started|first\s+took|enrolled))\b/i.test(text);
    let yearBad = false;
    if (year) {
      const y1 = year[1] || year[4] || year[5] || year[6];
      const label = year[1] ? `${year[1]}-${year[3] ? year[3] : ''}` : null;
      yearBad = !(CURRENT_YEARS.has(label) || (!label && y1 === '2026') || (year[1] === '2026' && /^(27|2027)$/.test(year[3] || '')));
    }
    return { m, courses, sender, dest, bad, yearBad: yearBad || otherYear };
  }

  let KNOWN = null; // every course code in the shipped data, set per ask() call
  let PREFIXES = null;
  /** Every course prefix that appears in the shipped data: a code outside it ("XYZ 9999") cannot be a Florida college course. */
  function knownPrefixes(data) {
    if (PREFIXES) return PREFIXES;
    PREFIXES = new Set();
    for (const pr of Object.values(data.pairs)) for (const r of pr.rows) for (const c of r.src) PREFIXES.add(c.slice(0, 3));
    return PREFIXES;
  }
  let CODES = null;
  /** Every course code the shipped data knows (equivalency rows, targets, college catalogs). */
  function knownCodes(data) {
    if (CODES) return CODES;
    CODES = new Set();
    for (const pr of Object.values(data.pairs)) for (const r of pr.rows) { for (const c of r.src) CODES.add(c); for (const c of r.tgt) CODES.add(c); }
    for (const c of Object.values(data.catalog || {})) for (const code of c.codes || []) CODES.add(code);
    return CODES;
  }
  function lookupRows(pair, code) {
    const exact = pair.rows.filter((r) => r.src.includes(code));
    if (exact.length) return exact;
    // the college's catalog code carries a combined-section "C" the lookup/matrix omits (or the other way round): same course
    const alt = /C$/.test(code) && !/\dC$/.test('') ? code.slice(0, -1) : code + 'C';
    if (/^[A-Z]{3}\d{4}C?$/.test(code) && pair.destination === 'uf') return pair.rows.filter((r) => r.src.includes(alt) && r.kind === 'tracking');
    return exact;
  }

  function decideCourse(pair, program, statuses, credit, asOf, reqs) {
    const have = new Map(statuses.map((s) => [s.code, s.status]));
    const codes = [...have.keys()];
    const per = [];
    for (const code of codes) {
      // USF "rule" rows (statewide numbering applied to a program's prerequisite list) answer program questions only;
      // without a program the lookup's own row decides how the course posts.
      const rows = lookupRows(pair, code).filter((r) => (!program || !r.prog || r.prog === program) && E.active(r, asOf) && !(pair.destination === 'usf' && !program && r.kind === 'rule'));
      per.push({ code, rows });
    }
    const hit = per.find((p) => p.rows.some((r) => r.st === 'equivalent' && r.kind !== 'elective'));
    // bundle rows first
    for (const p of per) {
      const bundle = p.rows.find((r) => r.st === 'equivalent' && r.src.length > 1);
      if (bundle) {
        const missing = bundle.src.filter((c) => !have.has(c));
        const pending = bundle.src.filter((c) => have.get(c) === 'in_progress');
        // a part that is only in progress is not done yet: partial, with that part still listed as missing
        const stillMissing = [...missing, ...pending];
        return { disposition: stillMissing.length ? 'bundle_partial' : 'bundle_complete', targets: requirementIdFor(reqs, pair.destination, program, bundle.tgt) || bundle.tgt, missing: stillMissing, row: bundle };
      }
    }
    const primary = per[0];
    if (!primary) return { disposition: 'not_listed', targets: [], missing: [] };
    const eq = hit ? hit.rows.find((r) => r.st === 'equivalent' && r.kind !== 'elective') : null;
    const denied = per.some((p) => p.rows.some((r) => r.st === 'no_equivalent'));
    // contradictory active records for one course (e.g. "no equivalent" next to a course match, or two different targets)
    const sigs = new Set();
    for (const p of per) for (const r of p.rows) if (r.src.length === 1 && r.kind !== 'rule') sigs.add(r.st === 'no_equivalent' ? 'NOEQ' : r.kind === 'elective' ? 'ELEC:' + r.tgt.join('+') : 'CRS:' + r.tgt.join('+'));
    if (sigs.size > 1 && per.some((p) => new Set(p.rows.filter((r) => r.src.length === 1 && r.kind !== 'rule').map((r) => (r.st === 'no_equivalent' ? 'NOEQ' : r.kind === 'elective' ? 'ELEC:' + r.tgt.join('+') : 'CRS:' + r.tgt.join('+')))).size > 1)) return { disposition: 'conflicting_records', targets: [], missing: [] };
    if (eq && denied) return { disposition: 'conflicting_records', targets: [], missing: [] };
    if (eq) return withCredit(pair, eq, hit.code, have, credit, reqs);
    const el = per.map((p) => p.rows.find((r) => r.kind === 'elective')).find(Boolean);
    if (el) return { disposition: 'elective_only', targets: el.tgt, missing: [], row: el };
    const no = per.map((p) => p.rows.find((r) => r.st === 'no_equivalent')).find(Boolean);
    if (no) return { disposition: 'no_equivalent', targets: [], missing: [], row: no };
    return { disposition: 'not_listed', targets: [], missing: [] };
  }

  /**
   * The requirements of a program that the question names by title ("Calculus II requirement", "Financial Accounting prerequisite",
   * "Programming Concepts"). Roman and arabic numerals are the same ("Calculus I" = "calculus 1"); a bare stem ("the calculus
   * prerequisite") names every requirement that shares it.
   */
  function namedRequirements(req, text) {
    const num = (t) => t.toLowerCase().replace(/[\u2010-\u2015]/g, '-').replace(/\biii\b/g, '3').replace(/\bii\b/g, '2').replace(/\bi\b/g, '1');
    const hay = ' ' + num(text).replace(/[^a-z0-9+\- ]/g, ' ').replace(/\s+/g, ' ') + ' ';
    const phrases = (label) => {
      // "Physics 2 with lab (or Physics with Calculus 2 with lab)": the alternate title names the requirement too
      const alts = [...label.matchAll(/\(\s*or\s+([^)]*)\)/gi)].map((m) => m[1]).filter((a) => !/\d{4}/.test(a));
      return [...new Set([...one(label), ...alts.flatMap((a) => one(a))])];
    };
    const one = (label) => {
      let t = num(label.replace(/\(.*?\)/g, ' '));
      t = t.replace(/\b(?:with|\+)\s+lab\b|\blab\b|\+\s*lab/g, ' ').replace(/\bwith\s+calculus\b|\bcalculus-based\b/g, ' ')
        .replace(/\b(?:principles\s+of|introduction\s+to|introductory|integrated\s+principles\s+of|survey\s+of|general|analytic(?:al)?\s+geometry\s+and|and\s+analytic(?:al)?\s+geometry|problem\s+solving\s+using)\b/g, ' ');
      t = t.replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim();
      // the label as written (minus lab and brackets) also counts: "Physics with Calculus 1"
      const full = num(label.replace(/\(.*?\)/g, ' ')).replace(/\b(?:with|\+)\s+lab\b|\blab\b|\+\s*lab/g, ' ').replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim();
      return [...new Set([full, t].filter(Boolean))];
    };
    const named = [];
    const stems = new Map();
    for (const q of req.requirements) for (const ph of phrases(q.label)) {
      for (const stem of [ph.replace(/\s*\d+$/, ''), ph.split(' for ')[0]]) if (stem && stem !== ph) stems.set(stem, [...(stems.get(stem) || []), q]);
    }
    const hits = [];
    for (const q of req.requirements) for (const ph of phrases(q.label)) if (hay.includes(' ' + ph + ' ')) hits.push({ q, ph });
    // a phrase inside a longer matched phrase is part of it ("calculus 1" inside "physics with calculus 1")
    for (const h of hits) if (!hits.some((o) => o.q !== h.q && o.ph.length > h.ph.length && o.ph.includes(h.ph)) && !named.includes(h.q)) named.push(h.q);
    // a bare stem names its requirements only when it is called a requirement ("the calculus prerequisite"), not when it is part of
    // a program name ("UF biology BA") or a course title ("cell biology")
    for (const [stem, qs] of stems) {
      if (new RegExp(' ' + stem + ' (?:prereq\\w*|prerequisites?|requirements?|class(?:es)?|courses?|credits?|sequence)\\b').test(hay)) for (const q of qs) if (!named.includes(q)) named.push(q);
    }
    return named;
  }

  /** The requirement whose option is exactly these courses ("CHM-SEQ", "ACG2021"): the thing a student actually needs to complete. */
  function requirementIdFor(reqs, dest, program, targets) {
    const req = reqs && program ? reqs[`${dest}__${program}`] : null;
    if (!req) return null;
    const r = req.requirements.find((q) => q.options.some((o) => o.courses.length === targets.length && o.courses.every((c) => targets.includes(c))));
    return r ? [r.id] : null;
  }

  function destCredits(reqs, dest, targets) {
    for (const [k, req] of Object.entries(reqs)) {
      if (!k.startsWith(dest + '__')) continue;
      for (const r of req.requirements) {
        // the requirement's credits are those of its canonical (first) option; alternates may carry other credit values
        const o = r.options.slice(0, 1).find((opt) => opt.courses.length === targets.length && opt.courses.every((c) => targets.includes(c)));
        if (o && r.credits != null) return r.credits;
      }
    }
    return null;
  }

  function withCredit(pair, row, code, have, credit, reqs) {
    const out = { targets: row.tgt, missing: [], row };
    const sc = ((pair.courses[code] || pair.courses[code.replace(/C$/, '')] || pair.courses[code + 'C'] || {})).c;
    const tc = row.tc != null ? row.tc : destCredits(reqs, pair.destination, row.tgt);
    out.credit_delta = sc != null && tc != null ? tc - sc : null;
    if (have.get(code) === 'in_progress') out.disposition = 'in_progress';
    else out.disposition = out.credit_delta > 0 ? 'credit_gap' : 'equivalent'; // a verified shortfall is always part of the answer
    return out;
  }

  // "UF accounting" as a major, not an accounting course ("financial accounting", "accounting 1", "accounting class")
  const NOT_COURSE = '(?!\\s+(?:class(?:es)?|courses?|sequence|credits?|equivalen\\w*|requirement\\b|prereq\\w*|\\d|i{1,2}\\b))';
  const UF_ACCOUNTING = new RegExp([
    '\\bbsac\\b',
    // "UF accounting prerequisites" is the major's list, so prereq/requirement words do not rescue it
    '\\b(?:uf|gators?|university\\s+of\\s+florida|warrington)(?:[\'\u2019]s)?\\s+(?:school\\s+of\\s+)?account(?:ing|ancy)\\b(?!\\s+(?:class(?:es)?|courses?|sequence|credits?|equivalen\\w*|\\d|i{1,2}\\b))',
    '\\bmajor\\b[^.?!;]{0,25}?\\baccount(?:ing|ancy)\\b' + NOT_COURSE,
    '\\bb\\.?\\s?s\\.?\\s+in\\s+account(?:ing|ancy)\\b',
    '\\b(?:become|be|want\\s+to\\s+be|becoming)\\s+an?\\s+(?:accountant|cpa)\\b',
    '\\baccount(?:ing|ancy)\\s+(?:major|degree|program)\\b',
    '\\b(?:major(?:ing)?|degree)\\s+in\\s+account(?:ing|ancy)\\b',
    // "applying to UF for accounting", "studying accounting at UF", "into accounting", "the accounting track at UF", "accounting concentration"
    '(?<!financial |managerial |cost |principles of |intro |introduction to |tax |auditing and |basic )\\baccount(?:ing|ancy)\\s+(?:track|concentration|specialization|pathway|school|department|student)\\b',
    '\\b(?:uf|ufl|gators?|university\\s+of\\s+florida|warrington)\\b[^.?!;]{0,40}?\\b(?:for|into|in|toward|towards|pursu\\w+|study\\w*|major\\w*)\\s+(?:the\\s+)?account(?:ing|ancy)\\b' + NOT_COURSE,
    '\\b(?:for|into|toward|towards|pursu\\w+|study\\w*|studying|major\\w*)\\s+(?:the\\s+)?account(?:ing|ancy)\\b' + NOT_COURSE + '[^.?!;]{0,30}?\\b(?:at|in|for|with|to)\\s+(?:the\\s+)?(?:uf|ufl|gators?|university\\s+of\\s+florida|warrington)\\b',
    '(?<!financial |managerial |cost |principles of |intro |introduction to |tax |auditing and |basic |[IVX]\\s)\\baccount(?:ing|ancy)\\s+(?:at|for|in)\\s+(?:the\\s+)?(?:uf|ufl|gators?|university\\s+of\\s+florida|warrington)\\b',
  ].join('|'), 'i');

  /** A stated grade below the program's minimum is never a "yes", whichever path produced the answer. */
  const GRADE = { A: 4, B: 3, C: 2, D: 1, F: 0 };
  const gradeValue = (g) => GRADE[g[0]] + (g[1] === '+' ? 0.3 : g[1] === '-' ? -0.3 : 0);
  const AFFIRM = ['equivalent', 'credit_gap', 'bundle_complete', 'in_progress', 'elective_only'];
  function gradeGate(data, r, asOf) {
    if (!r.program || !AFFIRM.includes(r.disposition)) return r;
    const pair = data.pairs[`${r.origin}__${r.destination}`];
    const req = data.reqs[`${r.destination}__${r.program}`];
    if (!pair || !req) return r;
    for (const c of r.course_statuses || []) {
      if (!c.grade || c.status !== 'completed') continue;
      const letter = /^[A-F]/.test(c.grade);
      const hit = E.audit(pair, req, { courses: [{ code: c.code, status: 'completed' }], asOf }).requirements
        .find((q) => q.min_grade && q.state !== 'none' && q.state !== 'unmapped' && (!letter || gradeValue(c.grade) < gradeValue(q.min_grade) - 1e-9));
      // a pass/fail or satisfactory mark does not show the letter grade the program's minimum asks for
      if (hit && !letter) return abstain('pass_fail_grade', { origin: r.origin, destination: r.destination, program: r.program, courses: r.courses, course_statuses: r.course_statuses, min_grade: hit.min_grade });
      if (hit) return Object.assign(r, { disposition: 'below_min_grade', min_grade: hit.min_grade, grade: c.grade, course: c.code, missing: [], credit_delta: null });
    }
    return r;
  }

  /** Answer a question against the shipped bundle. */
  function ask(data, text, opts = {}) {
    const seen = {};
    KNOWN = knownCodes(data);
    const r = route(data, text, opts, seen);
    if (seen.statuses) r.course_statuses = seen.statuses;
    // every typed course was failed, withdrawn or below a D: say that, not "not in the table"
    if (r.disposition === 'abstain' && seen.statuses && seen.statuses.length && seen.statuses.every((c) => c.status === 'not_taken') && r.abstain_reason === 'unknown_course') r.note = 'not_completed';
    const out = gradeGate(data, r, opts.asOf || new Date().toISOString().slice(0, 10));
    // an affirmative answer about the other courses must not read as covering one the student failed or withdrew from
    const skipped = (seen.statuses || []).filter((c) => c.status === 'not_taken' && c.grade).map((c) => c.code);
    if (skipped.length && AFFIRM.includes(out.disposition)) { out.note = 'other_not_completed'; out.not_counted = skipped; }
    return out;
  }

  function route(data, text, opts, seen) {
    const asOf = opts.asOf || new Date().toISOString().slice(0, 10);
    const p = parse(text);
    if (p.yearBad) return abstain('catalog_year');
    // a same-named college in another state ("santa fe in new mexico", "not the florida one")
    if (/\bnot\s+the\s+(?:florida|gainesville)\b|\bnew\s+mexico\b|\b(?:in|at|from)\s+(?:new\s+mexico|texas|georgia|ohio|california|new\s+york|north\s+carolina|south\s+carolina|alabama|arizona|colorado|illinois|michigan|virginia|washington)\b(?!\s+(?:tech|state|southern|institute|university|college|u\b|a&m))/i.test(text)) return abstain('unsupported_college');
    // a supported college mixed with an unsupported one / an unsupported destination in the same request
    if (p.bad.some((b) => b.role === 'dest') && p.dest) return abstain('unsupported_destination', { origin: p.sender, destination: p.dest });
    if (p.bad.some((b) => b.role === 'sender' && /\b(college|tallahassee|hillsborough|hcc|daytona|pasco|polk|seminole|eastern\s+florida|petersburg|indian\s+river|pensacola|lake|chipola|gateway|southwestern|keys|palm\s+beach)\b/i.test(b.text)) && p.sender) return abstain('unsupported_college', { destination: p.dest });
    if (p.bad.some((b) => b.role === 'sender') && !p.sender) return abstain('unsupported_college');
    if (p.bad.some((b) => b.role === 'dest') && !p.dest) return abstain('unsupported_destination');
    if (p.bad.length && p.sender && !p.dest) return abstain('unsupported_destination');
    if (p.bad.length && p.dest && !p.sender) return abstain('unsupported_college');
    if (!p.sender && !p.dest && !p.courses.length) return abstain('not_a_transfer_question');
    if (/\b(essay|laptop|personal\s+statement|recommendation\s+letter|resume|professor|instructor|syllabus|knowledge|(?:can|should)\s+i\s+take|sign\s+up|register(?:ing)?\s+for|class\s+schedule)\b/i.test(text)) return abstain('not_a_transfer_question');
    if (NONTRANSFER.test(text) && !p.courses.length) return abstain('not_a_transfer_question');
    if (ADMISSION.test(text.replace(/\bnot\s+(?:asking\s+about\s+|an?\s+|about\s+)?(?:admissions?|admit\w*|chances?)\b/gi, ' '))) return abstain('admission_decision');
    if (/\bshould\s+i\s+(?:major|study|pick|choose)|which\s+(?:is|one\s+is)\s+better|\bharder\b|\beasier\b|worth\s+it/i.test(text)) return abstain('not_a_transfer_question');
    if (!p.sender) return abstain(p.dest ? 'unsupported_college' : 'unsupported_college');
    if (!p.dest && !/\b(?:transfer\w*|credits?|count\w*|equivalen\w*|accept\w*|prereq\w*|prerequisite\w*|appl(?:y|ying)|articulat\w*|match\w*|satisf\w*|become|turn\s+into|come\s+in|requirement\w*)\b/i.test(text)) return abstain('not_a_transfer_question');
    if (!p.dest) return abstain('unsupported_destination');
    if (/\bfisher\b/i.test(text)) return abstain('unsupported_major', { origin: p.sender, destination: p.dest });
    {
      // every typed course is absent from the college's own (complete) catalog and from its equivalency rows: no such course
      const pr = data.pairs[`${p.sender}__${p.dest}`];
      const cat = data.catalog && data.catalog[p.sender];
      if (pr && cat && cat.status === 'complete' && p.courses.length) {
        const have = new Set(cat.codes);
        const bare = new Set(cat.codes.map((c) => c.replace(/[A-Z]$/, '')));
        const inRows = new Set(pr.rows.flatMap((r) => r.src).map((c) => c.replace(/[A-Z]$/, '')));
        const real = (c) => have.has(c) || bare.has(c.replace(/[A-Z]$/, '')) || inRows.has(c.replace(/[A-Z]$/, ''));
        if (p.courses.every((c) => !real(c.code))) return abstain('unknown_course', { origin: p.sender, destination: p.dest });
      }
    }
    if (p.dest === 'uf' && UF_ACCOUNTING.test(text)) return abstain('unsupported_major', { origin: p.sender, destination: p.dest });
    const pickedProgram = pickProgram(text, p.dest);
    if (pickedProgram.unsupported && !p.courses.length) return abstain('unsupported_major');
    if (pickedProgram.unsupported) return abstain('unsupported_major');
    const pair = data.pairs[`${p.sender}__${p.dest}`];
    if (!pair) return abstain('unsupported_college');
    const known = knownPrefixes(data);
    if (p.courses.length && p.courses.every((c) => !known.has(c.code.slice(0, 3)))) return abstain('unknown_course', { origin: p.sender, destination: p.dest });
    const statuses = inferStatuses(text, p.courses);
    // a course named twice (once with its D/W in the story, once in the question) is one course: a stated failing grade stands
    // unless another mention gives it a passing grade (a retake)
    const merged = [];
    for (const s of statuses) {
      const i = merged.findIndex((m) => m.code === s.code);
      if (i < 0) { merged.push(s); continue; }
      const a = merged[i];
      const failed = [a, s].find((x) => x.status === 'not_taken' && x.grade);
      const passed = [a, s].find((x) => x.status === 'completed' && x.grade);
      if (failed && !passed) merged[i] = failed;
      else if (passed) merged[i] = passed;
      else if (a.status === 'not_taken' && !a.grade && s.status !== 'not_taken') merged[i] = s;
      else if (a.status !== 'in_progress' && s.status === 'in_progress') merged[i] = s;
      else if (!a.grade && s.grade && s.status === a.status) merged[i] = s;
    }
    seen.statuses = merged.map((x) => ({ code: x.code, status: x.status, grade: x.grade || null }));
    const byCode = new Map();
    for (const s of merged) {
      if (s.status === 'not_taken') continue;
      byCode.set(s.code, s);
    }
    let uniq = [...byCode.values()];
    // a destination course named as the thing being asked about ("does that count as CGS 2531?", "...for ACG 2021") is the
    // target, not a course the student took: drop codes that are the published target of another listed course
    const isTarget = (c) => pair.rows.some((r) => r.tgt.includes(c.code) && r.src.every((x) => x !== c.code + 'L' && c.code !== x + 'L' && x !== c.code && uniq.some((u) => u.code === x)));
    const kept = uniq.filter((c) => !isTarget(c));
    if (kept.length && kept.length < uniq.length) uniq = kept;
    if (!uniq.length) return abstain('unknown_course', { origin: p.sender, destination: p.dest });
    const program = pickedProgram.program;
    const oneBundle = pair.rows.some((r) => r.src.length > 1 && (!program || !r.prog || r.prog === program) && uniq.every((s) => r.src.includes(s.code)));
    const statusAsk = /\b(nothing\s+else|that'?s\s+(?:it|all)|so\s+far|am\s+i\s+(?:set|ready|covered)|what\s+am\s+i\s+missing|how\s+close|where do i stand|status|prerequisites?\b.*\b(met|left|needed)|still need|what'?s left|remaining|how many (?:prereq\w*|requirements|courses|classes) |(?:my|degree|prereq\w*)\s+progress|progress\s+(?:check|report)|my plan|stand on each|met or)\b/i.test(text);
    // several courses + a credit-hours question and no checklist wording: answer course by course
    const creditMulti = uniq.length > 1 && !oneBundle && CREDIT.test(text) && !statusAsk && !/\b(left|missing|checklist|stand|status|prereqs? (?:met|done))\b/i.test(text);
    // a whole-program ask (plural requirements, "where do I stand", "what's left") rather than one named requirement
    const explicitStatus = /\b(requirements|prereqs|prerequisites|where\s+do\s+i\s+stand|what'?s\s+left|checklist|my\s+progress|what\s+am\s+i\s+missing|how\s+close)\b/i.test(text);
    // "USF bio prereqs: ..." is a label, not a whole-program ask
    const explicitStatusReq = /\b(requirements|prereqs|prerequisites|where\s+do\s+i\s+stand|what'?s\s+left|checklist|my\s+progress|what\s+am\s+i\s+missing|how\s+close)\b(?!\s*:)/i.test(text);
    const wantsStatus = program && !creditMulti && (explicitStatus || (!oneBundle && (uniq.length > 1 || statusAsk)));
    const reqEarly = program ? data.reqs[`${p.dest}__${program}`] : null;
    const reqLevel = /\b(?:is|are|was|were|am|been)\b[^.?]{0,40}\b(?:met|done|complete[d]?|covered|satisfied|fulfilled)\b|\bsatisf\w+|\bknock\w*\s+out|\bfulfill\w*|\bcount(?:s|ed)?\s+(?:yet|as\s+done|toward)|\bdoes\b[^?.]{0,30}\bcount\w*\s+(?:that|this|it|them)\s+as\s+the\b|\bcount(?:s|ed)?\b[^?.]{0,30}\bas\s+(?:done|complete|met|covered)|\bcheck\s+off|\brequirement\s+(?:met|done|complete)|\bcovers?\s+(?:the|my|that|this|it|UF|USF)\b|\bcheck(?:ed)?\s+off|\bwhere\s+(?:does|do)\s+(?:that|this|it)\s+leave|\brequirement\s+stand|\blab\b[^?]{0,40}\b(?:done|complete[d]?|covered|satisfied|met|checked\s+off)\s*\?\s*$|\b(?:covered|checked\s+off)\s*\?\s*$|\bcount(?:s|ed)?\b[^?.]{0,24}\b(?:as|for|toward|towards)\b[^?.]{0,40}\b(?:gen(?:eral)?|chem\w*|phys\w*|bio\w*|calc\w*|first|second|i|ii|1|2|lab)\b/i.test(text);
    if (reqEarly && reqLevel && !explicitStatusReq && !oneBundle && !(uniq.length === 1 && /\blecture\b/i.test(text) && !/\blab\b/i.test(text))) {
      // the question touches exactly one multi-part requirement (lecture + lab, or a two-course option): answer for that requirement
      const res = E.audit(pair, reqEarly, { courses: uniq.map((u) => ({ code: u.code, status: u.status })), asOf }); // grades are judged by gradeGate
      const touched = res.requirements.filter((r) => r.state !== 'none' && r.state !== 'unmapped');
      const t = touched.length === 1 ? touched[0] : null;
      if (t && t.parts && t.parts.length > 1) {
        const done = new Set(uniq.filter((u) => u.status === 'completed').map((u) => u.code));
        const need = [];
        for (const part of t.parts) {
          const srcs = part.row && part.row.src ? part.row.src : [part.code];
          for (const c of srcs) if (!done.has(c) && !need.includes(c)) need.push(c);
        }
        const complete = t.state === 'met';
        return Object.assign({ origin: p.sender, destination: p.dest, program, courses: uniq.map((x) => x.code), requirements: null, credit_delta: null, abstain_reason: null },
          { disposition: complete ? 'bundle_complete' : 'bundle_partial', targets: [t.id], missing: complete ? [] : need });
      }
    }
    const base = { origin: p.sender, destination: p.dest, program: program || null, courses: uniq.map((s) => s.code), requirements: null };
    const req = program ? data.reqs[`${p.dest}__${program}`] : null;
    const bundleHit = uniq.length >= 1 && uniq.some((s) => pair.rows.some((r) => r.src.length > 1 && r.src.includes(s.code) && (!program || !r.prog || r.prog === program)));
    if (wantsStatus && req) {
      const res = E.audit(pair, req, { courses: uniq, asOf });
      base.requirements = Object.fromEntries(res.requirements.map((r) => [r.id, r.state]));
      return Object.assign(base, { disposition: 'program_status', targets: [], missing: [], credit_delta: null, abstain_reason: null });
    }
    if (creditMulti) {
      const ds = uniq.map((u) => decideCourse(pair, program, [u], true, asOf, data.reqs));
      if (ds.every((d) => d.disposition === 'equivalent' || d.disposition === 'credit_gap')) {
        const gaps = ds.filter((d) => d.disposition === 'credit_gap');
        const pick = gaps.length ? gaps : ds;
        return Object.assign(base, { targets: [...new Set(pick.flatMap((d) => d.targets))], missing: [], credit_delta: gaps.length ? gaps[0].credit_delta : 0, disposition: gaps.length ? 'credit_gap' : 'equivalent', abstain_reason: null });
      }
    }
    // "what does the COURSE itself transfer in as": how the lookup posts it, not whether it meets a program prerequisite
    const postAsk = /\bcourse\s+itself\b|\btransfer(?:s|red)?\s+in\s+as\b|\bcome(?:s)?\s+in\s+as\b|\bpost(?:s|ed)?\s+as\b/i.test(text);
    const d = decideCourse(pair, postAsk ? null : program, uniq, CREDIT.test(text), asOf, data.reqs);
    if (d.disposition === 'conflicting_records') return abstain('conflicting_records', { origin: p.sender, destination: p.dest, program: program || null, courses: uniq.map((x) => x.code) });
    if (d.disposition === 'not_listed') {
      // the lookup has no row: a real course the lookup omits is "not listed"; a code the college's own catalog does not carry is unknown
      const cat = data.catalog && data.catalog[p.sender];
      if (cat && cat.status === 'complete') {
        const have = new Set(cat.codes);
        const bare = new Set(cat.codes.map((c) => c.replace(/[A-Z]$/, '')));
        const exists = uniq.some((u) => have.has(u.code) || bare.has(u.code.replace(/[A-Z]$/, '')));
        if (!exists) return abstain('unknown_course', { origin: p.sender, destination: p.dest, program: program || null, courses: uniq.map((x) => x.code) });
      }
    }
    // a real equivalency that is not what the question asked it to be ("does ENC 1101 satisfy the Programming Concepts prerequisite",
    // "does MAC 2311 satisfy Physics I"): the course transfers, but "does it meet this requirement" is not yes
    if (req && !postAsk && ['equivalent', 'credit_gap', 'in_progress', 'bundle_complete'].includes(d.disposition) && d.targets.length) {
      const named = namedRequirements(req, text);
      const pool = named.length ? named : req.requirements;
      const listed = new Set(pool.flatMap((q) => [q.id, ...q.options.flatMap((o) => o.courses)]));
      const asksRequirement = /\b(?:satisf\w*|fulfil\w*|meets?|meeting|prereq\w*|requirements?|required|covers?|covered|check(?:s|ed)?\s+off|fills?|counts?\s+(?:for|toward|towards|as))\b/i.test(text);
      if ((named.length || asksRequirement) && !d.targets.some((t) => listed.has(t))) return Object.assign(base, { disposition: 'not_a_prerequisite', targets: d.targets, missing: [], credit_delta: null, abstain_reason: null, row: d.row, named: named.map((q) => q.label) });
    }
    return Object.assign(base, { targets: d.targets, missing: d.missing, credit_delta: d.credit_delta == null ? null : d.credit_delta, disposition: d.disposition, abstain_reason: d.disposition === 'not_listed' ? 'unknown_course' : d.disposition === 'conflicting_records' ? 'conflicting_records' : null, row: d.row });
  }

  const api = { ask, parse, extractCourses, norm };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TPAAsk = api;
})(typeof window !== 'undefined' ? window : globalThis);
