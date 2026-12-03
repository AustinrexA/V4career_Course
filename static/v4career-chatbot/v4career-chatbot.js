/* =====================================================================
   V4Career Chatbot  -  predefined (no AI API) FAQ chatbot
   ---------------------------------------------------------------------
   INTEGRATION (2 lines in the portal page, before </body>):
     <link rel="stylesheet" href="/path/v4career-chatbot.css">
     <script src="/path/v4career-chatbot.js"></script>

   OPTIONAL CONFIG (put BEFORE the script tag):
     <script>
       window.V4CAREER_CONFIG = {
         webhookUrl: "https://YOUR-N8N/webhook/xxxx", // n8n Production Webhook URL
         defaultCountryCode: "91",                    // added when a 10-digit number is typed
         autoOpen: false,                             // open the window on page load
         logoUrl: ""                                  // override logo path if needed
       };
     </script>
   Never place API keys / WhatsApp credentials in this file.
   ===================================================================== */
(function () {
  "use strict";

  var CFG = Object.assign({
    webhookUrl: "",            // <- paste n8n Production Webhook URL here (or use V4CAREER_CONFIG)
    defaultCountryCode: "91",
    autoOpen: false,
    foeAlwaysVisible: false,   // false = show "Talk to FOE" only when needed
    logoUrl: ""
  }, window.V4CAREER_CONFIG || {});

  // Work out where this script lives so the logo is found without extra setup.
  var scriptEl = document.currentScript || (function () {
    var s = document.getElementsByTagName("script");
    for (var i = s.length - 1; i >= 0; i--) { if (/v4career-chatbot(\.min)?\.js/.test(s[i].src)) return s[i]; }
    return null;
  })();
  var BASE = scriptEl && scriptEl.src ? scriptEl.src.replace(/[^\/]*$/, "") : "";
  var LOGO = CFG.logoUrl || (BASE + "v4career-triangle-logo.svg");

  /* ------------------------------ FAQ CONTENT ------------------------------ */
  var FAQ = {
    services: { a: "V4Career offers Resume Building, Interview Mock-Up Sessions, Career Programs and Placement Assistance. Choose a service to learn more or request a call from our team." },
    resume: { a: "Yes. Our Resume Building service helps you present your skills, education, projects and work experience in a clear, professional format. Our team can explain the process, required details and current fees." },
    interview: { a: "Mock interview sessions help you practise interview questions and improve your confidence. Depending on the service, preparation may cover technical and HR interview rounds. Contact an FOE for the current session format." },
    career: { a: "V4Career can guide you on career development options in areas such as Full Stack Development, Python, Java, Data Science, AI, Cloud, Cybersecurity and other IT domains. Ask an FOE to confirm the currently available programs and suitable level." },
    placement: { a: "V4Career provides placement assistance and career guidance. The exact support depends on the selected service and candidate profile. A specific job or placement cannot be guaranteed." },
    fees: { a: "Fees depend on the selected program or service. Please request a call from an FOE for the latest approved fee details, payment options and any applicable offers." },
    duration: { a: "Course duration varies by program and learning level. Please tell us which program you are interested in, or request an FOE call for the current schedule." },
    mode: { a: "The available class mode can vary by program and batch. Please request an FOE call to confirm whether your selected program is currently offered online, offline or in a hybrid format." },
    accommodation: { a: "Accommodation availability and arrangements need to be confirmed by the V4Career team for the specific training location and batch. We do not want to give you incorrect information. Please request a call from an FOE." },
    food: { a: "Food facilities and charges depend on the training location and current arrangements. Please confirm this with an FOE before making travel or stay plans." },
    timings: { a: "Class timings depend on the program and batch. An FOE can share the latest weekday, weekend and daily timing options." },
    batches: { a: "Batch availability changes based on the program and enrolment schedule. Please request a call to confirm the next weekday or weekend batch." },
    recordings: { a: "Recording access depends on the selected program and its delivery policy. Please confirm recording availability and access duration with an FOE before registration." },
    certificate: { a: "Certificate eligibility and issuing conditions depend on the selected program. Please ask an FOE to confirm the certificate details for your chosen course." },
    payment: { a: "The registration and payment steps depend on the selected service or program. An FOE can explain the approved payment methods, registration requirements and next steps." },
    eligibility: { a: "Eligibility depends on the program and level. Freshers and working professionals may have different learning requirements. Tell us your education or experience level, or request an FOE call." },
    support: { a: "Choose Talk to FOE and share your name, phone number and interested service. The team can then follow up with you." }
  };

  /* --------------------------------- ICONS --------------------------------- */
  var S = 'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"';
  var F = 'viewBox="0 0 24 24" fill="currentColor"';
  var ICON = {
    cap: '<svg ' + F + ' width="28" height="28"><path d="M12 3.5 1.5 9 12 14.5 22.5 9z"/><path d="M5.5 12.2v4.1c0 1.6 3 3.2 6.5 3.2s6.500-1.600 6.500-3.200v-4.100L12 16z"/><rect x="21" y="9.500" width="1.500" height="6" rx=".75"/></svg>',
    briefcase: '<svg ' + F + ' width="28" height="28"><path d="M9 5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v1h4a2 2 0 0 1 2 2v4.500H3V8a2 2 0 0 1 2-2h4zm2 0v1h2V5z"/><path d="M3 14h7v1.500h4V14h7v4.500a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
    target: '<svg ' + S + ' width="24" height="24"><circle cx="11" cy="13" r="8"/><circle cx="11" cy="13" r="4.200"/><circle cx="11" cy="13" r="1" fill="currentColor"/><path d="m12 12 8-8M16 4h4v4"/></svg>',
    doc: '<svg ' + S + ' width="23" height="23"><path d="M6 3h8l5 5v13H6z"/><path d="M14 3v5h5M9.500 13h6M9.500 17h6M9.500 9.500H11"/></svg>',
    people: '<svg ' + F + ' width="24" height="24"><circle cx="9" cy="8" r="3.300"/><path d="M2.500 19.500c0-3.700 2.900-6.200 6.500-6.200s6.500 2.500 6.500 6.200z"/><circle cx="17" cy="9" r="2.600"/><path d="M16.400 13.400c3.100.1 5.100 2 5.100 5.300h-4.100c0-2-.4-3.700-1-5.300z"/></svg>',
    coins: '<svg ' + S + ' width="25" height="25"><ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v4c0 1.700 3.100 3 7 3s7-1.300 7-3V6M5 10v4c0 1.700 3.100 3 7 3s7-1.300 7-3v-4M5 14v4c0 1.700 3.100 3 7 3s7-1.300 7-3v-4"/></svg>',
    phone: '<svg ' + F + ' width="23" height="23"><path d="M6.600 10.800a15.100 15.100 0 0 0 6.600 6.600l2.200-2.200a1 1 0 0 1 1-.25c1.100.37 2.300.57 3.600.57a1 1 0 0 1 1 1V20a1 1 0 0 1-1 1C10.600 21 3 13.400 3 4a1 1 0 0 1 1-1h3.500a1 1 0 0 1 1 1c0 1.250.2 2.450.57 3.570a1 1 0 0 1-.25 1z"/></svg>',
    clip: '<svg ' + S + ' width="23" height="23"><path d="m20.500 11.500-8.200 8.200a5 5 0 0 1-7.100-7.100l8.600-8.600a3.300 3.300 0 0 1 4.700 4.700l-8.600 8.600a1.700 1.700 0 0 1-2.400-2.400l7.900-7.900"/></svg>',
    smile: '<svg ' + S + ' width="24" height="24"><circle cx="12" cy="12" r="9.500"/><path d="M8.300 14.200c.9 1.500 2.200 2.300 3.700 2.300s2.800-.8 3.700-2.300"/><circle cx="9" cy="9.700" r=".6" fill="currentColor"/><circle cx="15" cy="9.700" r=".6" fill="currentColor"/></svg>',
    send: '<svg ' + F + ' width="22" height="22"><path d="M3.400 20.400 20.700 13c.8-.3.8-1.700 0-2L3.400 3.600C2.700 3.300 2 3.900 2 4.600l0 5.200c0 .5.300.9.800 1L15 12l-12.200 1.200c-.5.100-.8.500-.8 1l0 5.200c0 .7.700 1.300 1.400 1z"/></svg>',
    min: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linecap="round"><path d="M5 12h14"/></svg>',
    close: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linecap="round"><path d="M5.500 5.500l13 13M18.500 5.500l-13 13"/></svg>',
    chev: '<svg viewBox="6 2 14 20" width="9" height="14" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"><path d="m9 5 7 7-7 7"/></svg>',
    chevBig: '<svg viewBox="6 2 14 20" width="10" height="16" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"><path d="m9 5 7 7-7 7"/></svg>',
    ticks: '<svg class="v4c-ticks" viewBox="0 0 18 11" fill="none" stroke="currentColor" stroke-width="1.600" stroke-linecap="round" stroke-linejoin="round"><path d="m1 6 3.500 3.500L11 1.500M7 8.500l1 1L16 1.500"/></svg>',
    grid: '<svg ' + S + ' width="22" height="22"><rect x="4" y="4" width="6.500" height="6.500" rx="1.500"/><rect x="13.500" y="4" width="6.500" height="6.500" rx="1.500"/><rect x="4" y="13.500" width="6.500" height="6.500" rx="1.500"/><rect x="13.500" y="13.500" width="6.500" height="6.500" rx="1.500"/></svg>',
    help: '<svg ' + S + ' width="23" height="23"><circle cx="12" cy="12" r="9"/><path d="M9.600 9.500a2.500 2.500 0 1 1 3.500 2.300c-.7.400-1.100.9-1.100 1.700M12 16.800v.2"/></svg>',
    clock: '<svg ' + S + ' width="22" height="22"><circle cx="12" cy="12" r="9"/><path d="M12 7v5.500l3.500 2"/></svg>',
    play: '<svg ' + S + ' width="22" height="22"><circle cx="12" cy="12" r="9"/><path d="m10 8.500 5 3.500-5 3.500z" fill="currentColor"/></svg>',
    check: '<svg ' + S + ' width="22" height="22"><circle cx="12" cy="12" r="9"/><path d="m8 12.300 2.800 2.800L16.200 9.500"/></svg>',
    home: '<svg ' + S + ' width="22" height="22"><path d="M3.500 11 12 3.500l8.500 7.500M5.500 9.500V20h13V9.500"/></svg>',
    trend: '<svg ' + S + ' width="24" height="24"><path d="m3 17 6-6 4 4 8-8M15 7h6v6"/></svg>',
    food: '<svg ' + S + ' width="22" height="22"><path d="M7 3v8M4.500 3v5a2.500 2.500 0 0 0 5 0V3M7 11v10M17 3c-2 1.500-3 4-3 7h3v11"/></svg>',
    bed: '<svg ' + S + ' width="22" height="22"><path d="M3 18V6M3 14h18v4M21 14v-2a3 3 0 0 0-3-3h-7v5"/><circle cx="7" cy="11" r="1.600"/></svg>',
    rupee: '<svg ' + S + ' width="22" height="22"><path d="M7 5h10M7 9h10M7 5c5 0 7 1.800 7 4s-2 4-7 4l7 6"/></svg>',
    laptop: '<svg ' + S + ' width="22" height="22"><rect x="5" y="5" width="14" height="10" rx="1.500"/><path d="M2.500 19h19"/></svg>',
    cert: '<svg ' + S + ' width="22" height="22"><rect x="3.500" y="4.500" width="17" height="12" rx="1.500"/><path d="M8 9h8M8 12.500h4M15 16.500l-.8 4 2-1.200 2 1.200-.8-4"/></svg>'
  };

  var USER_AVATAR =
    '<svg viewBox="0 0 44 44" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' +
    '<rect width="44" height="44" fill="#D3E5FA"/>' +
    '<path d="M5 44c1.200-9.500 7.500-13.500 17-13.500S37.800 34.500 39 44z" fill="#4C6E96"/>' +
    '<rect x="18.500" y="25.500" width="7" height="7" rx="3" fill="#F0B48A"/>' +
    '<circle cx="14.200" cy="20" r="1.800" fill="#F0B48A"/><circle cx="29.800" cy="20" r="1.800" fill="#F0B48A"/>' +
    '<ellipse cx="22" cy="19.500" rx="8" ry="9" fill="#FBCDA3"/>' +
    '<path d="M13.600 18.500c-1.400-7.500 3-12 9-12 6.300 0 10.200 4.300 8.400 12-.9-3.200-2.700-5.200-4.800-5.800-3.300 1.800-8.200 1.800-12.600 5.800z" fill="#1F2A44"/>' +
    '<circle cx="18.600" cy="20" r="1.050" fill="#1F2A44"/><circle cx="25.400" cy="20" r="1.050" fill="#1F2A44"/>' +
    '<path d="M18.800 24c1.900 2.200 4.500 2.200 6.400 0" fill="none" stroke="#B2552B" stroke-width="1.200" stroke-linecap="round"/>' +
    '</svg>';

  var EMOJIS = ["😊", "👍", "🙏", "😀", "😍", "🎓", "💼", "🚀", "🎯", "👋", "❤️", "🔥"];

  /* ------------------------------ BUILD MARKUP ------------------------------ */
  var root = document.getElementById("v4c-root");
  if (root && root.dataset.initialized === "1") return;
  if (!root) { root = document.createElement("div"); root.id = "v4c-root"; document.body.appendChild(root); }
  root.dataset.initialized = "1";

  root.innerHTML =
    '<button class="v4c-launcher" id="v4c-launcher" type="button" aria-label="Open V4Career Assistant" aria-expanded="false">' +
      '<img src="' + LOGO + '" alt="V4Career"><span class="v4c-live-dot"></span></button>' +
    '<section class="v4c-panel" id="v4c-panel" role="dialog" aria-label="V4Career Assistant" aria-hidden="true">' +
      '<header class="v4c-header">' +
        '<div class="v4c-header-logo"><img src="' + LOGO + '" alt="V4Career"></div>' +
        '<div class="v4c-header-sep"></div>' +
        '<div class="v4c-header-copy"><strong>V4Career Assistant</strong><span>Your Career Concierge <i></i> Online</span></div>' +
        '<button class="v4c-window-btn v4c-min" id="v4c-minimize" type="button" aria-label="Minimize chat">' + ICON.min + '</button>' +
        '<button class="v4c-window-btn" id="v4c-close" type="button" aria-label="Close chat">' + ICON.close + '</button>' +
      '</header>' +
      '<div class="v4c-body">' +
        '<div class="v4c-date-divider"><span>Today</span></div>' +
        '<div class="v4c-messages" id="v4c-messages" aria-live="polite"></div>' +
        '<div class="v4c-input-area">' +
          '<button class="v4c-attach" id="v4c-attach" type="button" aria-label="Attach your resume" title="Attach your resume">' + ICON.clip + '</button>' +
          '<input class="v4c-file" id="v4c-file" type="file" accept=".pdf,.doc,.docx" tabindex="-1" aria-hidden="true">' +
          '<form class="v4c-input-form" id="v4c-input-form" autocomplete="off">' +
            '<input class="v4c-input" id="v4c-input" type="text" placeholder="Type your question here..." maxlength="300" aria-label="Type your question">' +
            '<button class="v4c-emoji-btn" id="v4c-emoji-btn" type="button" aria-label="Insert emoji">' + ICON.smile + '</button>' +
          '</form>' +
          '<button class="v4c-send" id="v4c-send" type="button" aria-label="Send">' + ICON.send + '</button>' +
          '<div class="v4c-emoji-pop" id="v4c-emoji-pop"></div>' +
        '</div>' +
      '</div>' +
    '</section>';

  var panel = root.querySelector("#v4c-panel");
  var launcher = root.querySelector("#v4c-launcher");
  var messages = root.querySelector("#v4c-messages");
  var input = root.querySelector("#v4c-input");
  var form = root.querySelector("#v4c-input-form");
  var emojiPop = root.querySelector("#v4c-emoji-pop");
  var fileInput = root.querySelector("#v4c-file");
  var audience = "";
  var session = 0;           // increments on reset so stale timers don't write into a new chat

  /* -------------------------------- HELPERS -------------------------------- */
  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function nowTime() { return new Date().toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }); }
  function scrollBottom() { messages.scrollTop = messages.scrollHeight; }
  function botAvatar() { return '<div class="v4c-avatar bot"><img src="' + LOGO + '" alt=""></div>'; }

  function addMessage(text, who) {
    var row = el("div", "v4c-message " + (who === "user" ? "user" : "bot"));
    var bubble = el("div", "v4c-bubble");
    var body = el("div", "v4c-message-text"); body.textContent = text;
    var time = el("time");
    if (who === "user") {
      time.innerHTML = '<span>' + nowTime() + '</span>' + ICON.ticks;
      bubble.append(body, time);
      row.appendChild(bubble); row.insertAdjacentHTML("beforeend", '<div class="v4c-avatar user">' + USER_AVATAR + '</div>');
    } else {
      time.textContent = nowTime();
      bubble.append(body, time);
      row.insertAdjacentHTML("beforeend", botAvatar()); row.appendChild(bubble);
    }
    messages.appendChild(row); scrollBottom();
  }

  function addWelcome() {
    var row = el("div", "v4c-message bot");
    row.insertAdjacentHTML("beforeend", botAvatar());
    var bubble = el("div", "v4c-bubble");
    bubble.innerHTML = '<div class="v4c-message-text"><strong><span class="v4c-wave">👋</span> Hello!</strong><br>Welcome to V4Career. I\u2019m your Career\nAssistant. How can I help you today?</div>';
    var time = el("time"); time.textContent = nowTime(); bubble.appendChild(time);
    row.appendChild(bubble); messages.appendChild(row);
  }

  // Bot "typing" bubble, then the real message. Resolves when shown.
  function botSay(text, delay) {
    var my = session;
    return new Promise(function (resolve) {
      var row = el("div", "v4c-message bot");
      row.insertAdjacentHTML("beforeend", botAvatar());
      var bubble = el("div", "v4c-bubble", '<span class="v4c-typing"><i></i><i></i><i></i></span>');
      row.appendChild(bubble); messages.appendChild(row); scrollBottom();
      setTimeout(function () {
        if (my !== session) return resolve();
        row.remove(); addMessage(text, "bot"); resolve();
      }, delay || 550);
    });
  }

  function addSection(label) { var e = el("div", "v4c-section-label"); e.textContent = label; messages.appendChild(e); }

  // items: {label, icon, action, wide?, rich?}
  function addChoices(items, onPick) {
    var box = el("div", "v4c-options");
    items.forEach(function (item) {
      var b = el("button", "v4c-choice" + (item.wide ? " v4c-wide" : "")); b.type = "button";
      var ic = el("span", "v4c-ic", ICON[item.icon] || ICON.help);
      var lbl = el("span", "v4c-lbl");
      if (item.wide) { var strong = el("b"); strong.textContent = item.label; lbl.appendChild(strong); if (item.sub) lbl.appendChild(document.createTextNode(" " + item.sub)); }
      else lbl.textContent = item.label;
      b.appendChild(ic); b.appendChild(lbl);
      if (!item.wide) b.appendChild(el("span", "v4c-chev", ICON.chev));
      b.addEventListener("click", function () {
        clearPending();
        addMessage(item.userText || String(item.label).replace(/\n/g, " "), "user");
        item.action();
      });
      box.appendChild(b);
    });
    messages.appendChild(box); scrollBottom();
  }

  function clearPending() {
    var nodes = messages.querySelectorAll(".v4c-options,.v4c-section-label");
    for (var i = 0; i < nodes.length; i++) nodes[i].remove();
  }

  // "Talk to FOE" is shown only when it is needed: after an answer, when the bot cannot answer,
  // when the visitor asks for it, or after sharing a resume. Set foeAlwaysVisible:true in
  // V4CAREER_CONFIG to also show it in every menu (as in the original mock-up).
  var MENU_FOE = function () { return CFG.foeAlwaysVisible ? [FOE_ITEM()] : []; };
  var FOE_ITEM = function () { return { label: "Talk to FOE", sub: "(Request a Call)", icon: "phone", wide: true, userText: "Talk to FOE", action: showFOEForm }; };

  /* ------------------------------- CONVERSATION ------------------------------ */
  function showAudienceCards() {
    var grid = el("div", "v4c-audience-grid", "");
    [
      { v: "fresher", icon: "cap", t: "I\u2019m a Fresher", s: "Start and grow my\nIT career" },
      { v: "experienced", icon: "briefcase", t: "I\u2019m Experienced", s: "Upskill, switch or\nadvance my career" }
    ].forEach(function (c) {
      var b = el("button", "v4c-audience-card");
      b.type = "button";
      b.innerHTML = '<span class="v4c-card-icon">' + ICON[c.icon] + '</span><span class="v4c-card-copy"><b></b><small></small></span><span class="v4c-chevron">' + ICON.chevBig + '</span>';
      b.querySelector("b").textContent = c.t; b.querySelector("small").textContent = c.s;
      b.addEventListener("click", function () { clearPending(); addMessage(c.t, "user"); showAudience(c.v); });
      grid.appendChild(b);
    });
    messages.appendChild(grid); scrollBottom();
  }

  async function showMainMenu() {
    await botSay("How can I assist you today?");
    addChoices([
      { label: "I\u2019m a Fresher", icon: "cap", action: function () { showAudience("fresher"); } },
      { label: "I\u2019m Experienced", icon: "briefcase", action: function () { showAudience("experienced"); } },
      { label: "Our Services", icon: "grid", action: showServices },
      { label: "Fees & Programs", icon: "coins", action: function () { answerFAQ("fees"); } },
      { label: "Frequently Asked Questions", icon: "help", action: showFAQ },
      { label: "Interview Practice", icon: "target", action: function () { answerFAQ("interview"); } }
    ].concat(MENU_FOE()));
  }

  async function showAudience(type) {
    audience = type;
    await botSay(type === "fresher"
      ? "Great! Here are some common questions\nfor freshers. You can choose any to continue."
      : "Welcome! Here are some common questions\nfor experienced professionals.", 600);
    var items = type === "fresher" ? [
      { label: "Which program is\nsuitable for me?", icon: "target", action: function () { answerFAQ("career"); } },
      { label: "Can you help with\nmy resume?", icon: "doc", action: function () { answerFAQ("resume"); } },
      { label: "Do you provide\nplacement assistance?", icon: "people", action: function () { answerFAQ("placement"); } },
      { label: "What are the fees?", icon: "coins", action: function () { answerFAQ("fees"); } }
    ] : [
      { label: "Can I upskill or switch careers?", icon: "trend", action: function () { answerFAQ("career"); } },
      { label: "Can you improve\nmy resume?", icon: "doc", action: function () { answerFAQ("resume"); } },
      { label: "Do you provide\nplacement assistance?", icon: "people", action: function () { answerFAQ("placement"); } },
      { label: "What are the fees?", icon: "coins", action: function () { answerFAQ("fees"); } }
    ];
    items = items.concat(MENU_FOE());
    addChoices(items);
  }

  async function showServices() {
    await botSay("Here are the services you can explore.");
    addChoices([
      { label: "Resume Building", icon: "doc", action: function () { answerFAQ("resume"); } },
      { label: "Interview Mock-Up Sessions", icon: "target", action: function () { answerFAQ("interview"); } },
      { label: "Career Development Programs", icon: "trend", action: function () { answerFAQ("career"); } },
      { label: "Placement Assistance", icon: "people", action: function () { answerFAQ("placement"); } }
    ].concat(MENU_FOE()));
  }

  async function showFAQ() {
    await botSay("Here are some frequently asked questions. Select a topic to see the answer.");
    addSection("Classes, facilities & learning");
    addChoices([
      { label: "Online or offline classes?", icon: "laptop", action: function () { answerFAQ("mode"); } },
      { label: "Accommodation for offline classes?", icon: "bed", action: function () { answerFAQ("accommodation"); } },
      { label: "Food facilities?", icon: "food", action: function () { answerFAQ("food"); } },
      { label: "Class timings?", icon: "clock", action: function () { answerFAQ("timings"); } },
      { label: "Weekday or weekend batches?", icon: "grid", action: function () { answerFAQ("batches"); } },
      { label: "Class recordings?", icon: "play", action: function () { answerFAQ("recordings"); } },
      { label: "Course duration?", icon: "clock", action: function () { answerFAQ("duration"); } },
      { label: "Certificate?", icon: "cert", action: function () { answerFAQ("certificate"); } }
    ]);
    addSection("Fees & joining");
    addChoices([
      { label: "Fees and payment options", icon: "rupee", action: function () { answerFAQ("fees"); } },
      { label: "Registration procedure", icon: "check", action: function () { answerFAQ("payment"); } },
      { label: "Eligibility", icon: "help", action: function () { answerFAQ("eligibility"); } },
      { label: "Main menu", icon: "home", action: showMainMenu }
    ].concat(MENU_FOE()));
  }

  async function answerFAQ(key) {
    var entry = FAQ[key];
    if (!entry) { await botSay("I can help with V4Career\u2019s predefined topics. Please choose one of the options below."); return showFAQ(); }
    await botSay(entry.a, 650);
    addChoices([
      { label: "Ask another question", icon: "help", action: showFAQ },
      { label: "Main menu", icon: "home", action: showMainMenu },
      FOE_ITEM()
    ]);
  }

  async function showFOEForm() {
    await botSay("I\u2019d be happy to help arrange a call. Please share your details below.", 600);
    var row = el("div", "v4c-message bot");
    row.insertAdjacentHTML("beforeend", botAvatar());
    var bubble = el("div", "v4c-bubble v4c-form-bubble");
    bubble.innerHTML =
      '<form class="v4c-foe-form" novalidate>' +
        '<label>Your name<input name="name" required maxlength="80" placeholder="Enter your full name" autocomplete="name"></label>' +
        '<label>Mobile number<input name="phone" type="tel" inputmode="tel" autocomplete="tel" required placeholder="e.g. 98765 43210"></label>' +
        '<label>Interested service<select name="service"><option>Career Development Programs</option><option>Resume Building</option><option>Interview Mock-Up Sessions</option><option>Placement Assistance</option><option>Not sure yet</option></select></label>' +
        '<button class="v4c-submit" type="submit">Request a Call</button>' +
      '</form>';
    row.appendChild(bubble); messages.appendChild(row);
    bubble.querySelector("form").addEventListener("submit", submitFOE);
    scrollBottom();
    var first = bubble.querySelector("input"); if (first) first.focus({ preventScroll: true });
  }

  function normalisePhone(raw) {
    var s = String(raw || "").trim();
    var digits = s.replace(/\D/g, "");
    if (digits.length < 8 || digits.length > 15) return null;
    if (s.charAt(0) === "+") return "+" + digits;
    if (digits.length === 10 && CFG.defaultCountryCode) return "+" + CFG.defaultCountryCode + digits;
    return "+" + digits;
  }

  async function submitFOE(event) {
    event.preventDefault();
    var f = event.currentTarget;
    var name = f.elements.name.value.trim();
    if (!name) { f.elements.name.setCustomValidity("Please enter your name."); f.elements.name.reportValidity(); f.elements.name.addEventListener("input", function () { this.setCustomValidity(""); }, { once: true }); return; }
    var phone = normalisePhone(f.elements.phone.value);
    if (!phone) { var p = f.elements.phone; p.setCustomValidity("Please enter a valid mobile number (8 to 15 digits)."); p.reportValidity(); p.addEventListener("input", function () { p.setCustomValidity(""); }, { once: true }); return; }

    var payload = {
      event: "v4career_foe_call_request",
      name: name, phone: phone, service: f.elements.service.value,
      audience: audience || "not specified", source: "v4career_chatbot",
      pageUrl: location.href, createdAt: new Date().toISOString()
    };
    var btn = f.querySelector(".v4c-submit"); btn.disabled = true; btn.textContent = "Submitting request...";
    try {
      if (CFG.webhookUrl) {
        var ctrl = ("AbortController" in window) ? new AbortController() : null;
        var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, 15000) : null;
        var res = await fetch(CFG.webhookUrl, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload), signal: ctrl ? ctrl.signal : undefined });
        if (timer) clearTimeout(timer);
        if (!res.ok) throw new Error("Webhook returned " + res.status);
      } else {
        console.info("V4Career FOE demo request (no n8n webhook configured):", payload);
      }
      f.querySelectorAll("input,select,button").forEach(function (n) { n.disabled = true; });
      btn.textContent = "Request sent \u2713";
      await botSay("Thank you, " + name + "! Your call request has been recorded. Our team will contact you shortly.", 600);
      addChoices([{ label: "Back to main menu", icon: "home", action: showMainMenu }, { label: "Ask another question", icon: "help", action: showFAQ }]);
    } catch (err) {
      console.error("V4Career FOE request failed:", err);
      addMessage("We couldn\u2019t submit your request right now. Please try again or contact V4Career directly.", "bot");
      btn.disabled = false; btn.textContent = "Try Again";
    }
  }

  function handleTyped(value) {
    var q = value.toLowerCase();
    var rules = [
      [/^(hi|hii|hello|hey|menu|start|help|home)\b/, showMainMenu],
      [/talk to foe|speak to|call me|request.*call|\bfoe\b|contact|representative/, showFOEForm],
      [/online|offline|mode of class|class mode/, function () { return answerFAQ("mode"); }],
      [/hostel|accommodation|stay|room|place to stay/, function () { return answerFAQ("accommodation"); }],
      [/food|meal|lunch|canteen/, function () { return answerFAQ("food"); }],
      [/timing|schedule|time of class/, function () { return answerFAQ("timings"); }],
      [/weekend|weekday|saturday|sunday|batch/, function () { return answerFAQ("batches"); }],
      [/recording|recorded class/, function () { return answerFAQ("recordings"); }],
      [/duration|how long/, function () { return answerFAQ("duration"); }],
      [/certificate/, function () { return answerFAQ("certificate"); }],
      [/fee|price|cost|payment/, function () { return answerFAQ("fees"); }],
      [/register|registration|join|enrol|enroll/, function () { return answerFAQ("payment"); }],
      [/eligib|qualification|degree/, function () { return answerFAQ("eligibility"); }],
      [/resume|\bcv\b/, function () { return answerFAQ("resume"); }],
      [/interview|mock/, function () { return answerFAQ("interview"); }],
      [/placement|job/, function () { return answerFAQ("placement"); }],
      [/service/, showServices],
      [/program|course|domain|technology|career/, function () { return answerFAQ("career"); }],
      [/fresh(er)?|graduate/, function () { return showAudience("fresher"); }],
      [/experience|working professional/, function () { return showAudience("experienced"); }],
      [/thank/, async function () { await botSay("You\u2019re welcome! Is there anything else I can help you with?"); addChoices([{ label: "Main menu", icon: "home", action: showMainMenu }]) }]
    ];
    for (var i = 0; i < rules.length; i++) { if (rules[i][0].test(q)) { rules[i][1](); return; } }
    (async function () {
      await botSay("I\u2019m sorry, I don\u2019t have an answer for that yet. I can help with V4Career\u2019s common questions, or you can request a call from our team (FOE) for personal assistance.");
      addChoices([{ label: "Browse FAQs", icon: "help", action: showFAQ }, { label: "Main menu", icon: "home", action: showMainMenu }, FOE_ITEM()]);
    })();
  }

  /* ----------------------------- OPEN / CLOSE / FIT ----------------------------- */
  function openPanel() {
    panel.classList.add("v4c-open"); panel.setAttribute("aria-hidden", "false");
    launcher.setAttribute("aria-expanded", "true"); root.classList.add("v4c-is-open");
    fit(); setTimeout(function () { if (window.innerWidth > 560) input.focus({ preventScroll: true }); scrollBottom(); }, 230);
  }
  function minimizePanel() {
    panel.classList.remove("v4c-open"); panel.setAttribute("aria-hidden", "true");
    launcher.setAttribute("aria-expanded", "false"); root.classList.remove("v4c-is-open");
    emojiPop.classList.remove("v4c-show");
  }
  function resetChat() {
    session++; audience = ""; messages.innerHTML = ""; input.value = "";
    addWelcome(); showAudienceCards();
  }
  function closePanel() { minimizePanel(); setTimeout(resetChat, 260); }   // close = end chat

  // Keep the exact proportions of the design on short / narrow screens by scaling the whole panel.
  function fit() {
    var W = 520, H = 704, rightOffset = 108, bottomOffset = 48, margin = 12;
    var s = 1;
    if (window.innerWidth > 560) {
      s = Math.min(1, (window.innerHeight - bottomOffset - margin) / H, (window.innerWidth - rightOffset - margin) / W);
      s = Math.max(0.55, s);
    }
    root.style.setProperty("--v4c-fit", String(s));
  }

  /* --------------------------------- EVENTS --------------------------------- */
  launcher.addEventListener("click", function () { panel.classList.contains("v4c-open") ? minimizePanel() : openPanel(); });
  root.querySelector("#v4c-close").addEventListener("click", closePanel);
  root.querySelector("#v4c-minimize").addEventListener("click", minimizePanel);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && panel.classList.contains("v4c-open")) minimizePanel(); });
  window.addEventListener("resize", fit);

  function submitTyped() {
    var value = input.value.trim(); if (!value) return;
    input.value = ""; emojiPop.classList.remove("v4c-show");
    clearPending(); addMessage(value, "user"); handleTyped(value);
  }
  form.addEventListener("submit", function (e) { e.preventDefault(); submitTyped(); });
  root.querySelector("#v4c-send").addEventListener("click", submitTyped);

  // Emoji picker
  EMOJIS.forEach(function (em) {
    var b = el("button"); b.type = "button"; b.textContent = em; b.setAttribute("aria-label", "Insert " + em);
    b.addEventListener("click", function () {
      var s = input.selectionStart == null ? input.value.length : input.selectionStart;
      var e2 = input.selectionEnd == null ? s : input.selectionEnd;
      input.value = input.value.slice(0, s) + em + input.value.slice(e2);
      input.focus(); var pos = s + em.length; try { input.setSelectionRange(pos, pos); } catch (x) {}
      emojiPop.classList.remove("v4c-show");
    });
    emojiPop.appendChild(b);
  });
  root.querySelector("#v4c-emoji-btn").addEventListener("click", function (e) { e.stopPropagation(); emojiPop.classList.toggle("v4c-show"); });
  root.addEventListener("click", function (e) { if (!emojiPop.contains(e.target)) emojiPop.classList.remove("v4c-show"); });

  // Attach resume (file is NOT uploaded anywhere; FOE collects it securely)
  root.querySelector("#v4c-attach").addEventListener("click", function () { fileInput.click(); });
  fileInput.addEventListener("change", async function () {
    var f = fileInput.files && fileInput.files[0]; if (!f) return;
    var name = f.name.length > 34 ? f.name.slice(0, 31) + "..." : f.name;
    fileInput.value = "";
    clearPending(); addMessage("\uD83D\uDCCE " + name, "user");
    await botSay("Thanks for sharing your resume. For your privacy, please use Talk to FOE so our team can receive and review it securely.", 650);
    addChoices([{ label: "Main menu", icon: "home", action: showMainMenu }, FOE_ITEM()]);
  });

  /* ---------------------------------- START --------------------------------- */
  resetChat(); fit();
  if (CFG.autoOpen) openPanel();

  window.V4CareerChatbot = { open: openPanel, close: closePanel, minimize: minimizePanel, reset: resetChat, showFAQ: showFAQ, showMainMenu: showMainMenu };
})();
