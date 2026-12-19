/* 德语一号 · 13 章语法（对应《当代大学德语1》语法骨架）
   结构：window.GRAMMAR_CHAPTERS = [{id,no,title,de,summary,sections,questions}]
   section.type: p | list | table | examples | tip
   question.type: choice(a 索引) | fill(a 可接受答案数组) */
window.GRAMMAR_CHAPTERS = [
  {
    id: "g01", no: "01", title: "人称", de: "Personalpronomen",
    summary: "先把「谁」说清楚：人称代词第一格、sie 与 Sie、泛指 man。",
    sections: [
      { type: "p", html: "德语的人称代词分三个人称、单复数和尊称。第一格（Nominativ）做主语，回答 <b>wer?</b>（谁？）。" },
      { type: "table", title: "人称代词第一格", head: ["人称", "单数", "复数"], rows: [
        ["第一人称", "ich 我", "wir 我们"],
        ["第二人称", "du 你", "ihr 你们"],
        ["第三人称", "er 他 / sie 她 / es 它", "sie 他们/她们/它们"],
        ["尊称", "Sie 您", "Sie 您（们）"]
      ]},
      { type: "examples", items: [
        { de: "Ich bin Student.", zh: "我是大学生。" },
        { de: "Wie heißt du?", zh: "你叫什么名字？" },
        { de: "Sie ist Lehrerin.", zh: "她是女教师。" },
        { de: "Sie sind Studenten.", zh: "他们是大学生。/ 您是大学生。" },
        { de: "Man spricht hier Deutsch.", zh: "这里说德语。" }
      ]},
      { type: "tip", title: "三个必考点", html: "<b>1. sie 和 Sie：</b>小写 sie 是「她 / 他们」，大写 Sie 是尊称「您」，无论句中都大写。<br><b>2. es：</b>可指代中性名词（das Buch → es），也可作形式主语。<br><b>3. man：</b>泛指「人们」，动词永远用第三人称单数，如 man ist, man hat。" }
    ],
    questions: [
      { id: "g01q1", type: "choice", q: "___ bist Student.", options: ["Ich", "Du", "Er", "Wir"], a: 1, exp: "bist 是 du 的变位，所以主语是 Du。" },
      { id: "g01q2", type: "choice", q: "下面哪个词表示尊称「您」？", options: ["sie", "Sie", "ihr", "wir"], a: 1, exp: "尊称「您」是首字母大写的 Sie，动词用复数形式。" },
      { id: "g01q3", type: "fill", q: "___ bin Student.", a: ["Ich"], exp: "bin 只配 ich：Ich bin Student." },
      { id: "g01q4", type: "choice", q: "man 作主语时，动词用哪种形式？", options: ["第一人称单数", "第二人称单数", "第三人称单数", "第一人称复数"], a: 2, exp: "man 是泛指，动词用第三人称单数：man ist / man hat / man spricht。" },
      { id: "g01q5", type: "fill", q: "___ sind Studenten.（我们）", a: ["Wir"], exp: "sind 配 wir / sie / Sie：Wir sind Studenten." },
      { id: "g01q6", type: "choice", q: "Wir ___ Studenten.", options: ["bin", "bist", "ist", "sind"], a: 3, exp: "wir 的 sein 变位是 sind。" },
      { id: "g01q7", type: "choice", q: "（指一个小女孩）___ ist Schülerin.", options: ["Er", "Es", "Sie", "Ihr"], a: 2, exp: "女性用 sie；句首大写为 Sie，意思是「她」。" },
      { id: "g01q8", type: "choice", q: "「他」和「他们」分别是什么？", options: ["er / sie", "sie / er", "er / es", "es / sie"], a: 0, exp: "er = 他（单数阳性），sie = 他们（复数）。" }
    ]
  },
  {
    id: "g02", no: "02", title: "动词变位（现在时）", de: "Konjugation im Präsens",
    summary: "规则词尾、换音动词、以及 sein / haben / werden 三个必须背熟的动词。",
    sections: [
      { type: "p", html: "德语动词按人称变位：去掉词干后缀 <b>-en</b>，再加人称词尾。以 <b>machen</b> 为例：" },
      { type: "table", title: "规则动词词尾", head: ["人称", "词尾", "machen"], rows: [
        ["ich", "-e", "mache"], ["du", "-st", "machst"], ["er / sie / es", "-t", "macht"],
        ["wir", "-en", "machen"], ["ihr", "-t", "macht"], ["sie / Sie", "-en", "machen"]
      ]},
      { type: "p", html: "部分强变化动词在 <b>du</b> 和 <b>er/sie/es</b> 上换音：" },
      { type: "table", title: "换音动词", head: ["原形", "变化", "du", "er / sie / es"], rows: [
        ["sprechen 说", "e → i", "sprichst", "spricht"],
        ["lesen 读", "e → ie", "liest", "liest"],
        ["nehmen 拿", "e → i", "nimmst", "nimmt"],
        ["essen 吃", "e → i", "isst", "isst"],
        ["fahren 乘车/开", "a → ä", "fährst", "fährt"],
        ["laufen 跑", "a → ä", "läufst", "läuft"]
      ]},
      { type: "table", title: "sein / haben / werden", head: ["人称", "sein 是", "haben 有", "werden 成为/被"], rows: [
        ["ich", "bin", "habe", "werde"],
        ["du", "bist", "hast", "wirst"],
        ["er / sie / es", "ist", "hat", "wird"],
        ["wir", "sind", "haben", "werden"],
        ["ihr", "seid", "habt", "werdet"],
        ["sie / Sie", "sind", "haben", "werden"]
      ]},
      { type: "examples", items: [
        { de: "Ich lerne Deutsch.", zh: "我学德语。" },
        { de: "Du sprichst gut Deutsch.", zh: "你德语说得好。" },
        { de: "Er fährt nach Berlin.", zh: "他乘车去柏林。" },
        { de: "Wir sind Studenten.", zh: "我们是大学生。" },
        { de: "Hast du Zeit?", zh: "你有时间吗？" }
      ]},
      { type: "tip", title: "易错提醒", html: "词干以 <b>-d / -t</b> 结尾的动词，du 和 ihr 要加 <b>e</b>：arbeiten → du arbeitest, ihr arbeitet。换音只发生在 du 和 er/sie/es，wir/ihr/sie 用原词干。" }
    ],
    questions: [
      { id: "g02q1", type: "fill", q: "du ___ (machen)", a: ["machst"], exp: "词干 mach + du 词尾 -st → machst。" },
      { id: "g02q2", type: "choice", q: "sprechen：er ___", options: ["spricht", "sprechst", "sprecht", "sprechen"], a: 0, exp: "e → i 换音：er spricht。" },
      { id: "g02q3", type: "fill", q: "fahren：du ___", a: ["fährst"], exp: "a → ä：du fährst。" },
      { id: "g02q4", type: "fill", q: "sein：wir ___", a: ["sind"], exp: "wir sind。" },
      { id: "g02q5", type: "fill", q: "haben：ihr ___", a: ["habt"], exp: "ihr habt。" },
      { id: "g02q6", type: "choice", q: "nehmen：du ___", options: ["nimmst", "nehmst", "nehmt", "nimmt"], a: 0, exp: "nehmen 在 du 上换音并叠写 m：du nimmst。" },
      { id: "g02q7", type: "fill", q: "lesen：er ___", a: ["liest"], exp: "e → ie：er liest。" },
      { id: "g02q8", type: "choice", q: "werden：du ___", options: ["werdest", "wirst", "wirdst", "werdet"], a: 1, exp: "werden 不规则：du wirst。" },
      { id: "g02q9", type: "fill", q: "essen：er ___", a: ["isst"], exp: "e → i，词干以 ss 结尾不再加 s：er isst。" }
    ]
  },
  {
    id: "g03", no: "03", title: "冠词体系", de: "Artikel & Kasus",
    summary: "定冠词、不定冠词、否定冠词、物主冠词，以及 N/A/D 三格变化。",
    sections: [
      { type: "table", title: "定冠词（ der/die/das ）", head: ["格", "阳性", "中性", "阴性", "复数"], rows: [
        ["第一格 N（主语）", "der", "das", "die", "die"],
        ["第四格 A（宾语）", "den", "das", "die", "die"],
        ["第三格 D（间宾）", "dem", "dem", "der", "den (+n)"]
      ]},
      { type: "table", title: "不定冠词 ein 与否定冠词 kein", head: ["格", "阳性", "中性", "阴性", "复数"], rows: [
        ["N", "ein / kein", "ein / kein", "eine / keine", "— / keine"],
        ["A", "einen / keinen", "ein / kein", "eine / keine", "— / keine"],
        ["D", "einem / keinem", "einem / keinem", "einer / keiner", "— / keinen (+n)"]
      ]},
      { type: "p", html: "<b>物主冠词</b>（mein, dein, sein, ihr, unser, euer, Ihr）词尾和 ein / kein 完全一样：mein Vater, meine Mutter, mein Buch；第四格 meinen Vater；第三格 meinem Vater / meiner Mutter。" },
      { type: "examples", items: [
        { de: "Das ist der Mann.", zh: "这是那位先生。（N）" },
        { de: "Ich sehe den Mann.", zh: "我看见那位先生。（A）" },
        { de: "Ich helfe dem Mann.", zh: "我帮助那位先生。（D）" },
        { de: "Das ist eine Frau. — Ich habe keine Zeit.", zh: "这是一位女士。——我没有时间。" },
        { de: "Mein Bruder wohnt in einem Haus.", zh: "我哥哥住在一栋房子里。" }
      ]},
      { type: "tip", title: "核心口诀", html: "<b>第四格只有阳性变（der → den，ein → einen）；第三格全员变（der/das → dem，die → der，复数 → den + 名词加 -n）。</b><br>背单词时一定要连冠词一起背：der Tag、die Frau、das Buch。" }
    ],
    questions: [
      { id: "g03q1", type: "choice", q: "Ich sehe ___ Mann.", options: ["der", "den", "dem", "das"], a: 1, exp: "sehen + 第四格，阳性 der → den。" },
      { id: "g03q2", type: "fill", q: "Das ist ___ Buch.（ein）", a: ["ein"], exp: "Buch 是中性，第一格 ein Buch。" },
      { id: "g03q3", type: "choice", q: "Ich habe ___ Zeit.（否定）", options: ["kein", "keine", "keinen", "nicht"], a: 1, exp: "Zeit 是阴性 die Zeit，否定用 keine。" },
      { id: "g03q4", type: "fill", q: "Ich wohne in ___ Haus.（das）", a: ["dem"], exp: "in + 第三格（位置），das → dem。" },
      { id: "g03q5", type: "choice", q: "Wir gehen mit ___ Frau.", options: ["die", "der", "dem", "den"], a: 1, exp: "mit 永远接第三格，die Frau → der Frau。" },
      { id: "g03q6", type: "fill", q: "Das ist ___ Bruder.（mein）", a: ["mein"], exp: "Bruder 阳性第一格：mein Bruder。" },
      { id: "g03q7", type: "choice", q: "Ich helfe ___ Kind.", options: ["das", "dem", "den", "der"], a: 1, exp: "helfen 接第三格，das Kind → dem Kind。" },
      { id: "g03q8", type: "choice", q: "第四格（A）只有哪个性别会变？", options: ["阳性", "阴性", "中性", "复数"], a: 0, exp: "第四格只变阳性：der → den，ein → einen。" },
      { id: "g03q9", type: "fill", q: "复数第三格定冠词是 ___", a: ["den"], exp: "复数第三格定冠词是 den，名词词尾常加 -n。" },
      { id: "g03q10", type: "choice", q: "ein 的第三格阳性是", options: ["einem", "einen", "ein", "einer"], a: 0, exp: "ein 第三格阳性：einem。" }
    ]
  },
  {
    id: "g04", no: "04", title: "句式", de: "Satzstrukturen",
    summary: "陈述句动词第二位、一般疑问句动词第一位、特殊疑问句疑问词第一位。",
    sections: [
      { type: "p", html: "<b>1. 陈述句：变位动词永远在第二位。</b>第一位可以是主语，也可以是时间/地点状语；如果状语放第一位，主语就跑到动词后面。" },
      { type: "examples", items: [
        { de: "Ich lerne Deutsch.", zh: "我学德语。" },
        { de: "Heute lerne ich Deutsch.", zh: "今天我学德语。（动词仍在第二位）" },
        { de: "Ist das dein Buch?", zh: "这是你的书吗？（一般疑问句，动词第一位）" },
        { de: "Wo wohnst du?", zh: "你住在哪里？（特殊疑问句：疑问词第一位，动词第二位）" },
        { de: "Nehmen Sie bitte Platz!", zh: "您请坐！（祈使句：动词第一位）" }
      ]},
      { type: "table", title: "四种句式对比", head: ["句式", "结构", "例句"], rows: [
        ["陈述句", "主语/状语 + 动词 + …", "Ich bin Student."],
        ["一般疑问句（Ja/Nein-Frage）", "动词 + 主语 + …?", "Bist du Student?"],
        ["特殊疑问句（W-Frage）", "疑问词 + 动词 + 主语 + …?", "Woher kommst du?"],
        ["祈使句（Imperativ）", "动词 + 主语 + …!", "Kommen Sie bitte!"]
      ]},
      { type: "tip", title: "否定小补充", html: "否定名词用 <b>kein-</b>（Ich habe kein Geld.），否定动词、形容词或整句用 <b>nicht</b>（Ich arbeite nicht. / Das ist nicht gut.）。" }
    ],
    questions: [
      { id: "g04q1", type: "choice", q: "陈述句中，变位动词通常在第几位？", options: ["第一位", "第二位", "第三位", "句末"], a: 1, exp: "陈述句的变位动词永远在第二位。" },
      { id: "g04q2", type: "choice", q: "___ du Student?", options: ["Bist", "Ist", "Sind", "Bin"], a: 0, exp: "一般疑问句动词第一位，du 配 bist。" },
      { id: "g04q3", type: "fill", q: "Wo ___ du?（wohnen）", a: ["wohnst"], exp: "特殊疑问句：疑问词 + 动词 + 主语：Wo wohnst du?" },
      { id: "g04q4", type: "choice", q: "Heute ___ ich Deutsch.", options: ["lerne", "lernst", "lernen", "lernt"], a: 0, exp: "Heute 占第一位，动词仍在第二位，主语 ich，动词用 lerne。" },
      { id: "g04q5", type: "choice", q: "一般疑问句的变位动词在第几位？", options: ["第一位", "第二位", "第三位", "最后"], a: 0, exp: "Ja/Nein-Frage 把变位动词放第一位。" },
      { id: "g04q6", type: "choice", q: "___ Sie bitte Platz!", options: ["Nehmen", "Nimm", "Nehmt", "Genommen"], a: 0, exp: "祈使句尊称 Sie 用动词原形：Nehmen Sie bitte Platz!" },
      { id: "g04q7", type: "fill", q: "___ ist das?（这是谁）", a: ["Wer"], exp: "问人用 wer：Wer ist das?" },
      { id: "g04q8", type: "choice", q: "特殊疑问句的结构是？", options: ["疑问词第一位，动词第二位", "疑问词第二位，动词第一位", "动词第一位，疑问词最后", "主语第一位，动词第二位"], a: 0, exp: "W-Frage：疑问词 + 变位动词 + 主语 + …" },
      { id: "g04q9", type: "fill", q: "___ ist das?（这是什么）", a: ["Was"], exp: "问物用 was：Was ist das?" }
    ]
  },
  {
    id: "g05", no: "05", title: "疑问词", de: "Fragewörter",
    summary: "人、物、时间、原因、方式、地点六类疑问词一次理清。",
    sections: [
      { type: "table", title: "常用疑问词", head: ["类型", "疑问词", "含义", "例句"], rows: [
        ["人", "wer / wen / wem", "谁（N / A / D）", "Wer ist das? / Wen fragst du? / Wem hilfst du?"],
        ["物", "was", "什么", "Was ist das?"],
        ["时间", "wann", "什么时候", "Wann kommst du?"],
        ["原因", "warum", "为什么", "Warum lernst du Deutsch?"],
        ["方式/程度", "wie / wie viel", "怎么样 / 多少", "Wie heißt du? / Wie viel kostet das?"],
        ["地点", "wo / woher / wohin", "在哪儿 / 从哪儿来 / 去哪儿", "Wo wohnst du? / Woher kommst du? / Wohin gehst du?"]
      ]},
      { type: "examples", items: [
        { de: "Wer ist das?", zh: "这是谁？" },
        { de: "Woher kommen Sie?", zh: "您从哪里来？" },
        { de: "Wohin gehen Sie?", zh: "您去哪里？" },
        { de: "Wie viel kostet das?", zh: "这个多少钱？" },
        { de: "Warum lernst du Deutsch?", zh: "你为什么学德语？" }
      ]},
      { type: "tip", title: "易错点", html: "<b>wo 是静态「在哪儿」，woher 是「从哪儿来」，wohin 是「去哪儿」</b>，三个不能混。<b>wer</b> 问人第一格，<b>wen</b> 是第四格，<b>wem</b> 是第三格。" }
    ],
    questions: [
      { id: "g05q1", type: "fill", q: "___ ist das?（这是谁）", a: ["Wer"], exp: "问人第一格用 wer。" },
      { id: "g05q2", type: "choice", q: "___ kommst du? — Aus China.", options: ["Wo", "Woher", "Wohin", "Wann"], a: 1, exp: "回答是「从中国来」，问来处用 woher。" },
      { id: "g05q3", type: "choice", q: "___ gehst du? — Ins Kino.", options: ["Wo", "Woher", "Wohin", "Wie"], a: 2, exp: "问去哪儿用 wohin。" },
      { id: "g05q4", type: "fill", q: "___ wohnst du? — In Berlin.", a: ["Wo"], exp: "静态地点「住在哪儿」用 wo。" },
      { id: "g05q5", type: "choice", q: "___ lernst du Deutsch? — Weil ich in Deutschland studieren will.", options: ["Wann", "Warum", "Wie", "Wo"], a: 1, exp: "问原因用 warum。" },
      { id: "g05q6", type: "choice", q: "wen 是 wer 的哪种格？", options: ["第一格", "第二格", "第三格", "第四格"], a: 3, exp: "wer（N）→ wen（A）→ wem（D）。" },
      { id: "g05q7", type: "fill", q: "___ kostet das?（多少钱）", a: ["Wie viel", "Wieviel"], exp: "问价格用 Wie viel kostet das?" },
      { id: "g05q8", type: "choice", q: "问「你来自哪里？」用哪个词？", options: ["Wo", "Woher", "Wohin", "Wann"], a: 1, exp: "来自哪里 = woher。" }
    ]
  },
  {
    id: "g06", no: "06", title: "数字、时间、命令式", de: "Zahlen, Uhrzeit, Imperativ",
    summary: "基数词、钟点表达（halb / Viertel）、以及 du / ihr / Sie 三种命令式。",
    sections: [
      { type: "p", html: "<b>基数词：</b>0 null, 1 eins, 2 zwei, 3 drei, 4 vier, 5 fünf, 6 sechs, 7 sieben, 8 acht, 9 neun, 10 zehn, 11 elf, 12 zwölf；13–19 加 <b>-zehn</b>（dreizehn）；20 zwanzig；21 <b>einundzwanzig</b>（先个位再十位）；100 hundert。<br><b>序数词：</b>der erste（第一）, der zweite, der dritte, der vierte…" },
      { type: "table", title: "钟点表达（重点）", head: ["写法", "意思", "说明"], rows: [
        ["um 8 Uhr", "8:00", "um + 钟点，问句 Um wie viel Uhr…?"],
        ["8:15", "Viertel nach acht", "过一刻"],
        ["8:30", "halb neun", "halb 指向下一个整点，= 8 点半"],
        ["8:45", "Viertel vor neun", "差一刻九点"],
        ["7:30", "halb acht", "7 点半"]
      ]},
      { type: "table", title: "命令式（Imperativ）", head: ["对象", "构成", "例句（machen / aufstehen）"], rows: [
        ["du", "词干（不加 -st，常省略 -e）", "Mach! / Steh auf!"],
        ["ihr", "词干 + -t", "Macht! / Steht auf!"],
        ["Sie", "动词原形 + Sie", "Machen Sie! / Stehen Sie auf!"],
        ["wir", "动词原形 + wir", "Machen wir! / Stehen wir auf!"]
      ]},
      { type: "examples", items: [
        { de: "Wie viel Uhr ist es? — Es ist halb acht.", zh: "几点了？——七点半。" },
        { de: "Um wie viel Uhr beginnt der Unterricht?", zh: "课程几点开始？" },
        { de: "Sprich bitte langsamer!", zh: "请说慢一点！" },
        { de: "Stehen Sie bitte auf!", zh: "请您站起来！" }
      ]},
      { type: "tip", title: "命令式注意", html: "du 命令式要去掉 -st，换音动词保留换音：sprechen → <b>Sprich!</b>，fahren → <b>Fahr!</b>。可分动词的前缀放句末：<b>Steh auf!</b> / <b>Stehen Sie auf!</b>" }
    ],
    questions: [
      { id: "g06q1", type: "choice", q: "7:30 德语怎么说？", options: ["halb sieben", "halb acht", "sieben halb", "Viertel nach sieben"], a: 1, exp: "halb + 下一个整点：halb acht = 7:30。" },
      { id: "g06q2", type: "choice", q: "7:15 德语怎么说？", options: ["Viertel vor sieben", "Viertel nach sieben", "halb sieben", "Viertel nach acht"], a: 1, exp: "Viertel nach sieben = 7:15。" },
      { id: "g06q3", type: "fill", q: "___ (machen) Sie die Hausaufgaben!", a: ["Machen"], exp: "尊称 Sie 的命令式用原形：Machen Sie…!" },
      { id: "g06q4", type: "choice", q: "du 命令式：sprechen →", options: ["Sprech!", "Sprich!", "Sprechen!", "Spricht!"], a: 1, exp: "du 命令式保留换音 e→i：Sprich!" },
      { id: "g06q5", type: "fill", q: "— Um wie viel Uhr beginnt es? — ___ acht Uhr.", a: ["Um"], exp: "钟点前用介词 um：um acht Uhr。" },
      { id: "g06q6", type: "choice", q: "21 的德语是", options: ["einundzwanzig", "zwanzigeins", "zwanzig ein", "zwanzigundeins"], a: 0, exp: "21 = einundzwanzig（个位 + und + 十位，连写）。" },
      { id: "g06q7", type: "choice", q: "aufstehen 的 Sie 命令式是", options: ["Stehen Sie auf!", "Aufstehen Sie!", "Steh Sie auf!", "Stehen auf Sie!"], a: 0, exp: "尊称命令式：动词原形 + Sie，可分前缀放句末。" },
      { id: "g06q8", type: "fill", q: "Viertel vor acht 是 7 点 ___ 分。（填数字）", a: ["45"], exp: "Viertel vor acht = 7:45，即 7 点 45 分。" }
    ]
  },
  {
    id: "g07", no: "07", title: "情态动词", de: "Modalverben",
    summary: "六大情态动词、möchte 的礼貌用法、框结构，以及口语里的过去时。",
    sections: [
      { type: "table", title: "六大意情态动词", head: ["动词", "含义", "例句"], rows: [
        ["dürfen", "允许 / 可以（nicht dürfen = 禁止）", "Darf ich rauchen?"],
        ["können", "能、会（能力/可能）", "Ich kann gut schwimmen."],
        ["mögen", "喜欢", "Ich mag Kaffee."],
        ["müssen", "必须、不得不", "Ich muss lernen."],
        ["sollen", "应该（别人要求）", "Du sollst mehr schlafen."],
        ["wollen", "想要、打算", "Wir wollen nach Berlin fahren."]
      ]},
      { type: "table", title: "现在时变位", head: ["人称", "dürfen", "können", "mögen", "müssen", "sollen", "wollen"], rows: [
        ["ich", "darf", "kann", "mag", "muss", "soll", "will"],
        ["du", "darfst", "kannst", "magst", "musst", "sollst", "willst"],
        ["er/sie/es", "darf", "kann", "mag", "muss", "soll", "will"],
        ["wir", "dürfen", "können", "mögen", "müssen", "sollen", "wollen"],
        ["ihr", "dürft", "könnt", "mögt", "müsst", "sollt", "wollt"],
        ["sie/Sie", "dürfen", "können", "mögen", "müssen", "sollen", "wollen"]
      ]},
      { type: "p", html: "<b>框结构（Satzklammer）：</b>情态动词变位后占第二位，实义动词用<b>原形放句末</b>。<br><b>möchte</b>（想要）是 mögen 的虚拟形式，语气比 wollen 客气：ich möchte, du möchtest, er möchte, wir möchten, ihr möchtet, sie möchten。<br><b>过去时：</b>口语中情态动词用过去时比完成时更常见：musste, konnte, wollte, durfte, sollte, mochte。" },
      { type: "examples", items: [
        { de: "Ich muss heute Deutsch lernen.", zh: "我今天必须学德语。" },
        { de: "Kannst du mir helfen?", zh: "你能帮我吗？" },
        { de: "Ich möchte einen Kaffee, bitte.", zh: "我想要一杯咖啡，谢谢。" },
        { de: "Hier darf man nicht rauchen.", zh: "这里禁止吸烟。" },
        { de: "Er konnte gestern nicht kommen.", zh: "他昨天不能来。" }
      ]},
      { type: "tip", title: "易错提醒", html: "<b>nicht müssen</b> = 不必（≠ 禁止）；<b>nicht dürfen</b> = 禁止。情态动词本身变位，后面的实义动词永远用原形。" }
    ],
    questions: [
      { id: "g07q1", type: "choice", q: "Peter ___ heute nicht kommen.（不能）", options: ["kann", "kannst", "könnt", "können"], a: 0, exp: "Peter 是第三人称单数，können → kann。" },
      { id: "g07q2", type: "fill", q: "Du ___ die Hausaufgaben machen.（必须）", a: ["musst"], exp: "du müssen → musst。" },
      { id: "g07q3", type: "choice", q: "___ Sie Kaffee?（礼貌地想要）", options: ["Mögen", "Möchten", "Wollen", "Können"], a: 1, exp: "礼貌表达「想要」用 möchten：Möchten Sie Kaffee?" },
      { id: "g07q4", type: "choice", q: "表示「禁止」用", options: ["nicht dürfen", "nicht müssen", "nicht sollen", "nicht wollen"], a: 0, exp: "nicht dürfen = 不被允许 = 禁止；nicht müssen = 不必。" },
      { id: "g07q5", type: "choice", q: "情态动词句里，实义动词用什么形式、放哪里？", options: ["原形放句末", "过去分词放句末", "原形放第二位", "变位形式放句末"], a: 0, exp: "框结构：情态动词第二位，实义动词原形句末。" },
      { id: "g07q6", type: "fill", q: "Wir ___ zur Schule gehen.（必须/不得不）", a: ["müssen"], exp: "wir müssen。" },
      { id: "g07q7", type: "choice", q: "sollen 最接近的意思是", options: ["想要", "应该（别人要求）", "能够", "喜欢"], a: 1, exp: "sollen 表示受别人要求「应该做」。" },
      { id: "g07q8", type: "fill", q: "Er ___ (können) gut Deutsch.", a: ["kann"], exp: "er können → kann。" },
      { id: "g07q9", type: "choice", q: "können 的「你」形式是", options: ["kannst", "könnst", "könnt", "kann"], a: 0, exp: "du kannst。" }
    ]
  },
  {
    id: "g08", no: "08", title: "可分动词与不可分动词", de: "Trennbare & untrennbare Verben",
    summary: "哪些前缀要拆到句末，哪些永远不拆；以及第二分词怎么加 ge-。",
    sections: [
      { type: "p", html: "<b>可分动词</b>：常见前缀 <b>auf-, ein-, an-, aus-, mit-, zu-, vor-, fern-, hin-, her-, weiter-</b>。现在时里，变位动词在第二位，<b>前缀拆下来放句末</b>。" },
      { type: "examples", items: [
        { de: "Ich stehe um sieben Uhr auf.", zh: "我七点起床。" },
        { de: "Der Unterricht fängt um neun Uhr an.", zh: "课程九点开始。" },
        { de: "Ich kaufe im Supermarkt ein.", zh: "我在超市购物。" }
      ]},
      { type: "p", html: "句中有情态动词时，可分动词<b>合起来以原形放句末</b>：Ich muss früh <b>aufstehen</b>. 命令式也拆：<b>Steh auf!</b>" },
      { type: "p", html: "<b>不可分动词</b>：前缀 <b>be-, ge-, er-, ver-, zer-, ent-, emp-, miss-</b>，永远不拆，第二分词也不加 ge-：besuchen → besucht，verstehen → verstanden，erzählen → erzählt。以 <b>-ieren</b> 结尾的动词同样不加 ge-：studieren → studiert，buchstabieren → buchstabiert。" },
      { type: "table", title: "第二分词对比", head: ["类型", "构成", "例子"], rows: [
        ["规则动词", "ge- + 词干 + -t", "machen → gemacht"],
        ["可分动词", "前缀 + ge- + 词干 + -t/-en", "aufstehen → aufgestanden；einkaufen → eingekauft"],
        ["不可分动词", "不加 ge-", "besuchen → besucht"],
        ["-ieren 动词", "不加 ge-", "studieren → studiert"]
      ]},
      { type: "tip", title: "区分口诀", html: "<b>be- / ge- / er- / ver- / zer- / ent- / emp-：不拆；<br>auf- / ein- / an- / aus- / mit- / zu- / vor-：大概率拆。</b>遇到新词先查词典确认。" }
    ],
    questions: [
      { id: "g08q1", type: "choice", q: "aufstehen 现在时「我」的正确说法是", options: ["Ich stehe um 7 Uhr auf.", "Ich aufstehe um 7 Uhr.", "Ich stehe auf um 7 Uhr.", "Ich auf stehe um 7 Uhr."], a: 0, exp: "变位动词第二位，前缀 auf 放句末。" },
      { id: "g08q2", type: "choice", q: "哪个前缀不可分？", options: ["auf-", "mit-", "ver-", "ein-"], a: 2, exp: "ver- 是不可分前缀，verstehen 等永不拆。" },
      { id: "g08q3", type: "choice", q: "Ich muss heute früh ___", options: ["aufstehen", "aufzustehen", "stehe auf", "aufgestanden"], a: 0, exp: "情态动词后面用原形，可分动词合写放句末：aufstehen。" },
      { id: "g08q4", type: "choice", q: "besuchen 的第二分词是", options: ["gebesucht", "besucht", "besuchen", "besuchtet"], a: 1, exp: "be- 不可分，不加 ge-：besucht。" },
      { id: "g08q5", type: "choice", q: "eingekauft 的原形是", options: ["einkaufen", "eingekaufen", "kaufen ein", "aufkaufen"], a: 0, exp: "可分动词 einkaufen 的第二分词：ein + ge + kauf + t。" },
      { id: "g08q6", type: "fill", q: "erzählen 的第二分词", a: ["erzählt"], exp: "er- 不可分，不加 ge-：erzählt。" },
      { id: "g08q7", type: "choice", q: "mitkommen 的「你」形式是", options: ["du kommst mit", "du mitkommst", "du kommst mitgekommen", "du kamst mit"], a: 0, exp: "mit 是可分前缀，现在时拆到句末：du kommst mit。" },
      { id: "g08q8", type: "choice", q: "下面哪个口诀正确？", options: ["be-/ge-/er-/ver-/zer-/ent- 不拆分", "be-/ge-/er-/ver-/zer-/ent- 要拆分", "auf-/ein-/an- 不拆分", "所有前缀都拆分"], a: 0, exp: "be-/ge-/er-/ver-/zer-/ent-/emp- 不可分。" }
    ]
  },
  {
    id: "g09", no: "09", title: "现在完成时", de: "Perfekt",
    summary: "haben / sein 怎么选、第二分词怎么变、句子怎么摆。",
    sections: [
      { type: "p", html: "公式：<b>haben / sein 的现在时变位（第二位）+ 第二分词（句末）</b>。例如：Ich <b>habe</b> das Buch <b>gelesen</b>. / Ich <b>bin</b> nach Berlin <b>gefahren</b>." },
      { type: "table", title: "助动词怎么选", head: ["助动词", "情况", "例子"], rows: [
        ["haben", "绝大多数动词", "machen, lernen, lesen, essen, sprechen…"],
        ["sein", "移动（位置变化）", "gehen, kommen, fahren, fliegen, laufen"],
        ["sein", "状态变化 / 特殊", "aufstehen, einschlafen, werden, bleiben, passieren, sein"]
      ]},
      { type: "table", title: "第二分词构成", head: ["类型", "规则", "例子"], rows: [
        ["规则动词", "ge- + 词干 + -t", "machen → gemacht, lernen → gelernt"],
        ["不规则动词", "ge- + 变形词干 + -en", "sprechen → gesprochen, finden → gefunden, lesen → gelesen"],
        ["不可分前缀 / -ieren", "不加 ge-", "besuchen → besucht, studieren → studiert"],
        ["可分动词", "前缀 + ge- + 词干 + -t/-en", "einkaufen → eingekauft, aufstehen → aufgestanden"]
      ]},
      { type: "examples", items: [
        { de: "Ich habe Deutsch gelernt.", zh: "我学了德语。" },
        { de: "Er hat das Buch gelesen.", zh: "他读了这本书。" },
        { de: "Wir sind nach Berlin gefahren.", zh: "我们乘车去了柏林。" },
        { de: "Sie ist um 7 Uhr aufgestanden.", zh: "她七点起床了。" },
        { de: "Ich habe in Berlin studiert.", zh: "我在柏林上过大学。" }
      ]},
      { type: "tip", title: "易错提醒", html: "<b>bleiben</b>（停留）虽然不移动，也用 sein：Ich bin zu Hause geblieben. <b>passieren</b>（发生）也用 sein：Was ist passiert? 注意可分动词的第二分词是把前缀和 ge 合在一起：<b>aufgestanden</b>，不是 geaufstanden。" }
    ],
    questions: [
      { id: "g09q1", type: "fill", q: "Ich ___ (haben) das Buch gelesen.", a: ["habe"], exp: "ich haben → habe。" },
      { id: "g09q2", type: "choice", q: "Ich ___ nach Berlin gefahren.", options: ["habe", "bin", "werde", "ist"], a: 1, exp: "fahren 表移动，完成时用 sein：Ich bin gefahren。" },
      { id: "g09q3", type: "choice", q: "Er ___ um 7 Uhr aufgestanden.", options: ["hat", "ist", "war", "habe"], a: 1, exp: "aufstehen 是状态变化，用 sein：Er ist aufgestanden。" },
      { id: "g09q4", type: "fill", q: "machen → 第二分词", a: ["gemacht"], exp: "规则动词：ge + mach + t = gemacht。" },
      { id: "g09q5", type: "fill", q: "sprechen → 第二分词", a: ["gesprochen"], exp: "不规则：ge + sproch + en = gesprochen。" },
      { id: "g09q6", type: "choice", q: "studieren → 第二分词", options: ["gestudiert", "studiert", "studieren", "studierte"], a: 1, exp: "-ieren 结尾不加 ge-：studiert。" },
      { id: "g09q7", type: "choice", q: "besuchen → 第二分词", options: ["gebesucht", "besucht", "besuchen", "besuchtet"], a: 1, exp: "be- 不可分，不加 ge-：besucht。" },
      { id: "g09q8", type: "choice", q: "einkaufen → 第二分词", options: ["eingekauft", "geeingekauft", "einkauft", "gekauft ein"], a: 0, exp: "可分动词：ein + ge + kauf + t = eingekauft。" },
      { id: "g09q9", type: "choice", q: "bleiben 的完成时助动词是", options: ["haben", "sein", "werden", "tun"], a: 1, exp: "bleiben 特殊，完成时用 sein：Ich bin geblieben。" },
      { id: "g09q10", type: "choice", q: "现在完成时的框架结构是", options: ["助动词第二位 + 第二分词句末", "助动词句末 + 第二分词第二位", "第二分词第二位 + 助动词句末", "助动词第一位 + 第二分词第二位"], a: 0, exp: "haben/sein 变位占第二位，第二分词放句末。" }
    ]
  },
  {
    id: "g10", no: "10", title: "介词", de: "Präpositionen",
    summary: "永远接三格的、永远接四格的、以及「静三动四」的方位介词。",
    sections: [
      { type: "p", html: "<b>永远接第三格（D）：</b>aus, bei, mit, nach, seit, von, zu。口诀：<b>aus bei mit nach seit von zu</b>。" },
      { type: "p", html: "<b>永远接第四格（A）：</b>für, gegen, um, durch, ohne。口诀：<b>durch für gegen ohne um</b>。" },
      { type: "p", html: "<b>静三动四（Wechselpräpositionen）：</b>in, an, auf, über, unter, vor, hinter, neben, zwischen。问 <b>Wo?</b>（在哪儿，静止）用第三格；问 <b>Wohin?</b>（去哪儿，方向）用第四格。" },
      { type: "table", title: "静三动四对比", head: ["介词", "Wo?（D，状态）", "Wohin?（A，方向）"], rows: [
        ["in", "Das Buch ist in der Tasche.", "Ich lege das Buch in die Tasche."],
        ["auf", "Das Buch liegt auf dem Tisch.", "Ich lege das Buch auf den Tisch."],
        ["an", "Das Bild hängt an der Wand.", "Ich hänge das Bild an die Wand."],
        ["neben", "Die Schule ist neben dem Park.", "Ich gehe neben den Park."]
      ]},
      { type: "table", title: "常见缩写", head: ["介词 + 冠词", "缩写", "例子"], rows: [
        ["an + dem", "am", "am Montag"],
        ["in + dem", "im", "im Haus"],
        ["in + das", "ins", "ins Kino"],
        ["bei + dem", "beim", "beim Arzt"],
        ["von + dem", "vom", "vom Bahnhof"],
        ["zu + dem", "zum", "zum Unterricht"],
        ["zu + der", "zur", "zur Schule"]
      ]},
      { type: "examples", items: [
        { de: "Ich fahre mit dem Bus.", zh: "我坐公交车去。" },
        { de: "Das Geschenk ist für dich.", zh: "这个礼物是给你的。" },
        { de: "Wir gehen ins Kino.", zh: "我们去看电影。" },
        { de: "Das Buch liegt auf dem Tisch.", zh: "书在桌子上。" }
      ]},
      { type: "tip", title: "易错提醒", html: "判断静三动四先找动词：<b>liegen / stehen / sitzen</b> 表状态用 D；<b>legen / stellen / setzen</b> 表动作方向用 A。考试常考缩写：zum = zu dem，zur = zu der，beim = bei dem，vom = von dem。" }
    ],
    questions: [
      { id: "g10q1", type: "choice", q: "Ich fahre mit ___ Bus.", options: ["dem", "den", "der", "das"], a: 0, exp: "mit 永远接第三格，der Bus → dem Bus。" },
      { id: "g10q2", type: "fill", q: "Das Geschenk ist für ___ (du).", a: ["dich"], exp: "für 接第四格，du → dich。" },
      { id: "g10q3", type: "choice", q: "Ich gehe in ___ Schule.（方向）", options: ["die", "der", "dem", "den"], a: 0, exp: "gehen 表方向用第四格：in die Schule。" },
      { id: "g10q4", type: "choice", q: "Das Buch liegt auf ___ Tisch.（位置）", options: ["den", "dem", "der", "das"], a: 1, exp: "liegen 表状态，用第三格：auf dem Tisch。" },
      { id: "g10q5", type: "fill", q: "Ich fahre zu ___ (die) Universität.", a: ["der"], exp: "zu 永远接第三格，die Universität → der Universität（常缩写成 zur Universität）。" },
      { id: "g10q6", type: "choice", q: "ohne 后面接", options: ["第三格", "第四格", "第二格", "第三或第四格"], a: 1, exp: "ohne 永远接第四格：ohne mich。" },
      { id: "g10q7", type: "choice", q: "方位介词里：Wo? 和 Wohin? 分别用", options: ["第三格 / 第四格", "第四格 / 第三格", "都用第三格", "都用第四格"], a: 0, exp: "静三动四：Wo? 用 D，Wohin? 用 A。" },
      { id: "g10q8", type: "fill", q: "in + das = ___", a: ["ins"], exp: "in + das 缩写为 ins。" },
      { id: "g10q9", type: "choice", q: "哪个介词永远接第四格？", options: ["mit", "nach", "für", "seit"], a: 2, exp: "für 永远接第四格；mit/nach/seit 接第三格。" },
      { id: "g10q10", type: "choice", q: "哪个介词永远接第三格？", options: ["durch", "gegen", "bei", "um"], a: 2, exp: "bei 永远接第三格；durch/gegen/um 接第四格。" },
      { id: "g10q11", type: "fill", q: "bei + dem = ___", a: ["beim"], exp: "bei + dem 缩写为 beim。" }
    ]
  },
  {
    id: "g11", no: "11", title: "方位动词", de: "Lokalverben",
    summary: "stellen/stehen、legen/liegen、hängen 的及物与不及物，配合静三动四。",
    sections: [
      { type: "table", title: "动词对（动作 A vs 状态 D）", head: ["动作（方向，A格）", "状态（位置，D格）", "例子"], rows: [
        ["stellen 竖放、立", "stehen 竖立着", "Ich stelle die Flasche hin. / Die Flasche steht da."],
        ["legen 平放", "liegen 平躺着", "Ich lege das Buch hin. / Das Buch liegt da."],
        ["hängen 挂（及物）", "hängen 挂着（不及物）", "Ich hänge das Bild auf. / Das Bild hängt da."],
        ["setzen 让…坐下", "sitzen 坐着", "Ich setze das Kind hin. / Das Kind sitzt da."]
      ]},
      { type: "p", html: "记忆法：<b>动作用 -en/-legen/-stellen（及物，第四格）；状态用 -en 的不及物形式 liegen/stehen（第三格）。</b>hängen 写法一样，靠「是否带宾语」区分：我挂画 → 及物 + A；画挂着 → 不及物 + D。" },
      { type: "examples", items: [
        { de: "Ich stelle die Flasche auf den Tisch.", zh: "我把瓶子放到桌上。（动作 + A）" },
        { de: "Die Flasche steht auf dem Tisch.", zh: "瓶子在桌上。（状态 + D）" },
        { de: "Ich lege das Buch in die Tasche.", zh: "我把书放进包里。（动作 + A）" },
        { de: "Das Buch liegt in der Tasche.", zh: "书在包里。（状态 + D）" },
        { de: "Sie hängt das Bild an die Wand.", zh: "她把画挂到墙上。（及物 + A）" },
        { de: "Das Bild hängt an der Wand.", zh: "画挂在墙上。（不及物 + D）" }
      ]},
      { type: "tip", title: "一句话口诀", html: "动作 → stellen / legen / hängen + 第四格；状态 → stehen / liegen / hängen + 第三格。hängen 兼两用，靠及物/不及物区分。" }
    ],
    questions: [
      { id: "g11q1", type: "choice", q: "Ich ___ das Buch auf den Tisch.", options: ["lege", "liege", "stehe", "stelle"], a: 0, exp: "把书平放 → legen（及物 + A）。" },
      { id: "g11q2", type: "choice", q: "Das Buch ___ auf dem Tisch.", options: ["legt", "liegt", "steht", "stellt"], a: 1, exp: "书平躺在桌上 → liegen（状态 + D）。" },
      { id: "g11q3", type: "choice", q: "Die Flasche ___ auf dem Tisch.（直立着）", options: ["stellt", "legt", "steht", "liegt"], a: 2, exp: "瓶子立着 → stehen。" },
      { id: "g11q4", type: "fill", q: "Ich ___ (stellen) die Lampe in die Ecke.", a: ["stelle"], exp: "ich stellen → stelle，表动作方向。" },
      { id: "g11q5", type: "choice", q: "Das Bild ___ an der Wand.（挂着，状态）", options: ["hängt", "hängen", "hängst", "gehängt"], a: 0, exp: "状态句主语 Das Bild 是第三人称单数：hängt。" },
      { id: "g11q6", type: "choice", q: "动作（方向）用___，状态（位置）用___", options: ["第四格 / 第三格", "第三格 / 第四格", "都用第三格", "都用第四格"], a: 0, exp: "静三动四：动作方向用 A，状态位置用 D。" },
      { id: "g11q7", type: "choice", q: "hängen 作「把……挂上去」（及物）时接", options: ["第三格", "第四格", "第二格", "介词"], a: 1, exp: "及物 hängen 表动作方向，接第四格。" },
      { id: "g11q8", type: "choice", q: "stellen 和 stehen 的区别是", options: ["stellen 表动作，stehen 表状态", "stellen 表状态，stehen 表动作", "两者都表状态", "两者都表动作"], a: 0, exp: "stellen = 竖放（动作）；stehen = 竖立（状态）。" },
      { id: "g11q9", type: "fill", q: "Das Buch ___ (liegen) auf dem Tisch.", a: ["liegt"], exp: "er/sie/es liegen → liegt。" }
    ]
  },
  {
    id: "g12", no: "12", title: "过去时", de: "Präteritum",
    summary: "haben、sein、情态动词的过去时最常用；规则动词加 -te，不规则动词单独记。",
    sections: [
      { type: "table", title: "haben / sein 过去时", head: ["人称", "haben", "sein"], rows: [
        ["ich", "hatte", "war"], ["du", "hattest", "warst"], ["er/sie/es", "hatte", "war"],
        ["wir", "hatten", "waren"], ["ihr", "hattet", "wart"], ["sie/Sie", "hatten", "waren"]
      ]},
      { type: "table", title: "情态动词过去时", head: ["原形", "过去时（ich / er）", "过去时（du）"], rows: [
        ["müssen", "musste", "musstest"], ["können", "konnte", "konntest"], ["wollen", "wollte", "wolltest"],
        ["dürfen", "durfte", "durftest"], ["sollen", "sollte", "solltest"], ["mögen", "mochte", "mochtest"]
      ]},
      { type: "p", html: "<b>规则动词：</b>词干 + <b>-te</b>：machen → machte, lernen → lernte, wohnen → wohnte（词尾：-te, -test, -te, -ten, -tet, -ten）。<br><b>不规则动词需单独记：</b>gehen → ging, kommen → kam, sprechen → sprach, lesen → las, sehen → sah, fahren → fuhr, geben → gab, nehmen → nahm, finden → fand, heißen → hieß, wissen → wusste, werden → wurde。" },
      { type: "p", html: "<b>使用场景：</b>日常口语里，<b>haben / sein / 情态动词</b>通常直接用过去时（Ich hatte keine Zeit. / Wir waren in Berlin. / Er konnte nicht kommen.）；其他动词口语常用现在完成时。书面叙事（童话、小说、报道）则大量用过去时。" },
      { type: "examples", items: [
        { de: "Ich hatte gestern keine Zeit.", zh: "我昨天没时间。" },
        { de: "Wir waren letzte Woche in Berlin.", zh: "我们上周在柏林。" },
        { de: "Er konnte nicht kommen.", zh: "他没能来。" },
        { de: "Ich machte meine Hausaufgaben.", zh: "我做了作业。" },
        { de: "Sie ging nach Hause.", zh: "她回家了。" }
      ]},
      { type: "tip", title: "易错提醒", html: "情态动词过去时词尾和规则动词过去时一样（-te, -test…），但词干要单独背：können → <b>konn</b>te，müssen → <b>muss</b>te（注意不是 musste 的 ss 写成 ß）。" }
    ],
    questions: [
      { id: "g12q1", type: "fill", q: "Ich ___ (haben, Präteritum) keine Zeit.", a: ["hatte"], exp: "haben 过去时 ich hatte。" },
      { id: "g12q2", type: "fill", q: "Wir ___ (sein, Präteritum) in Berlin.", a: ["waren"], exp: "sein 过去时 wir waren。" },
      { id: "g12q3", type: "choice", q: "können 的过去时（er）", options: ["kannte", "konnte", "könnte", "kann"], a: 1, exp: "können → konnte。" },
      { id: "g12q4", type: "fill", q: "machen 的过去时：ich ___", a: ["machte"], exp: "规则动词词干 + te：machte。" },
      { id: "g12q5", type: "choice", q: "gehen 的过去时（er）", options: ["ging", "gehte", "gegangt", "geht"], a: 0, exp: "gehen 不规则：ging。" },
      { id: "g12q6", type: "choice", q: "sprechen 的过去时（er）", options: ["sprach", "sprechte", "sprachte", "spricht"], a: 0, exp: "sprechen 不规则：sprach。" },
      { id: "g12q7", type: "choice", q: "口语里更常用过去时（而不是完成时）的是", options: ["所有动词", "haben / sein / 情态动词", "只有规则动词", "只有可分动词"], a: 1, exp: "口语中 haben、sein 和情态动词更常用过去时。" },
      { id: "g12q8", type: "fill", q: "müssen 的过去时（er）", a: ["musste"], exp: "müssen → musste。" },
      { id: "g12q9", type: "fill", q: "sein 的过去时：du ___", a: ["warst"], exp: "sein 过去时 du warst。" }
    ]
  },
  {
    id: "g13", no: "13", title: "代副词", de: "Präpositionaladverbien",
    summary: "wo(r)+介词提问、da(r)+介词指代；只代物不代人。",
    sections: [
      { type: "p", html: "构成：<b>wo(r) + 介词</b> 用来提问事物，<b>da(r) + 介词</b> 用来指代事物。介词以<b>元音</b>开头时加 <b>r</b>，以<b>辅音</b>开头时直接拼。" },
      { type: "table", title: "加不加 r", head: ["介词开头", "疑问", "指代"], rows: [
        ["元音开头（an, auf, in, über, um…）", "wo + r + 介词：woran, worauf, worüber", "da + r + 介词：daran, darauf, darüber"],
        ["辅音开头（mit, für, von, zu…）", "wo + 介词：womit, wofür, wovon, wozu", "da + 介词：damit, dafür, davon, dazu"]
      ]},
      { type: "p", html: "<b>核心限制：只代物 / 事，不代人。</b>问人要用「介词 + wen（第四格）/ wem（第三格）」：Für wen ist das Geschenk? / Mit wem sprichst du?" },
      { type: "table", title: "高频固定搭配", head: ["动词 + 介词", "疑问", "指代"], rows: [
        ["denken an + A 想", "woran", "daran"],
        ["warten auf + A 等待", "worauf", "darauf"],
        ["einladen zu + D 邀请", "wozu", "dazu"],
        ["beginnen mit + D 开始", "womit", "damit"],
        ["sprechen über + A 谈论", "worüber", "darüber"],
        ["sich freuen auf + A 期待", "worauf", "darauf"],
        ["ab|hängen von + D 取决于", "wovon", "davon"]
      ]},
      { type: "examples", items: [
        { de: "Woran denkst du? — Ich denke an meine Prüfung.", zh: "你在想什么？——我在想我的考试。" },
        { de: "Worauf wartest du? — Ich warte auf den Bus.", zh: "你在等什么？——我在等公交车。" },
        { de: "Mit wem sprichst du? — Mit meinem Lehrer.", zh: "你在和谁说话？——和我的老师。" },
        { de: "Womit schreibst du? — Mit einem Bleistift.", zh: "你用什么东西写字？——用铅笔。" },
        { de: "Ich freue mich darauf.", zh: "我很期待这件事。" }
      ]},
      { type: "tip", title: "一句话判断", html: "先看问的是<b>人</b>还是<b>物</b>：人 → 介词 + wen/wem；物 → wo(r) + 介词。再看介词首字母：<b>元音加 r，辅音不加</b>。" }
    ],
    questions: [
      { id: "g13q1", type: "fill", q: "___ denkst du?（想什么事）", a: ["Woran"], exp: "denken an，an 以元音开头，加 r：Woran denkst du?" },
      { id: "g13q2", type: "choice", q: "warten auf + 物，疑问词用", options: ["worauf", "woran", "womit", "wozu"], a: 0, exp: "auf 以元音开头：wo + r + auf = worauf。" },
      { id: "g13q3", type: "choice", q: "sprechen über + 物，疑问词用", options: ["worüber", "wovon", "wofür", "worauf"], a: 0, exp: "über 以元音开头：wo + r + über = worüber。" },
      { id: "g13q4", type: "fill", q: "da + mit = ___", a: ["damit"], exp: "mit 以辅音开头，直接拼：damit。" },
      { id: "g13q5", type: "choice", q: "问人「和谁一起」用", options: ["mit wem", "womit", "wer mit", "woran"], a: 0, exp: "人不用代副词，用介词 + wem（第三格）：Mit wem…?" },
      { id: "g13q6", type: "choice", q: "介词以辅音开头时，wo/da 后面", options: ["不加 r", "必须加 r", "加 s", "加 e"], a: 0, exp: "元音开头才加 r，辅音开头直接拼。" },
      { id: "g13q7", type: "fill", q: "wo + zu = ___", a: ["wozu"], exp: "zu 以辅音开头：wozu。" },
      { id: "g13q8", type: "choice", q: "daran 用来指代", options: ["人", "物或事", "只指女性", "只指地点"], a: 1, exp: "da(r)+介词只指代物或事，不指人。" },
      { id: "g13q9", type: "fill", q: "wo + an = ___", a: ["Woran"], exp: "an 以元音开头，加 r：woran。" },
      { id: "g13q10", type: "choice", q: "「你在想谁？」（问人）用", options: ["An wen denkst du?", "Woran denkst du?", "Wem denkst du?", "Wer denkst du?"], a: 0, exp: "denken an + 第四格，问人用 an wen。" }
    ]
  }
];
