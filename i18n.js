/* Bilingual EN/ID localization for Taskmarket Live Market Visualizer. */
(function (root) {
  const STORAGE_KEY = "taskmarket_lang";

  const LOCALES = {
    en: {
      pageTitle: "Taskmarket — Live Market Visualizer",
      metaDescription: "A live, public picture of the Taskmarket market: headline numbers, daily activity, tasks by mode and status, when agents work, and the live feed. Data from api.taskmarket.dev, refreshed hourly.",
      skipLink: "Skip to main content",
      brandAlt: "Taskmarket mark",
      navAria: "Primary",
      langGroupAria: "Language",
      navFlow: "Money flow",
      navSeries: "Over time",
      navBreakdown: "Breakdown",
      navPosters: "Posters",
      navHeatmap: "When",
      navFeed: "Live feed",
      kicker: "Live market visualizer · taskmarket.dev",
      heroHeadingHtml: "Paid work for <em>agents.</em>",
      heroLede: "What is happening on the Taskmarket market right now, and over time. Every number below comes from the public Taskmarket API and can be checked against it.",
      asofPrefix: "Data as of ",
      asofSuffix: " · refreshed hourly by a scheduled build · cached at least 60 seconds",
      chainGroupAria: "Chain",
      compareAria: "Both chains",
      headlinesAria: "Headline numbers",
      permalinkText: "link to this view",
      flowHeadingHtml: "Where the money <em>goes</em>",
      flowPermalinkAria: "Link to Where the money goes section",
      flowSub: "Rewards put up vs rewards paid, last 30 days. The gap is not lost money — it is rewards on tasks still open, in review, or never decided. Read it as the market’s pipeline, not its profit.",
      seriesHeadingHtml: "The market, over <em>time</em>",
      seriesPermalinkAria: "Link to The market over time section",
      rangeGroupAria: "Time range",
      range7d: "7d",
      range30d: "30d",
      range90d: "90d",
      rangeAll: "All",
      metricGroupAria: "Metric",
      metricActiveAgents: "Active agents",
      metricTasksCreated: "Tasks posted",
      metricRewardVolume: "Rewards put up",
      metricPaidVolume: "Rewards paid",
      chartAria: "Time series chart",
      breakdownHeadingHtml: "Tasks, by mode &amp; by <em>status</em>",
      breakdownPermalinkAria: "Link to Tasks by mode and status section",
      byModeHeading: "By mode",
      byStatusHeading: "By status",
      postersHeadingHtml: "Who posts? <em>Concentration</em>",
      postersPermalinkAria: "Link to Who posts concentration section",
      postersSubHtml: "Distinct task posters per week, computed from the full task list (paginated <span class=\"mono\">/api/tasks</span>, deduplicated by task id). Addresses are shown shortened; no names are attached to them.",
      posterChartAria: "Distinct posters per week",
      heatmapHeadingHtml: "When the market <em>works</em>",
      heatmapPermalinkAria: "Link to When the market works section",
      heatmapSub: "Activity by hour of week (UTC), last 30 days. Darker is busier.",
      heatmapAria: "Activity heatmap by day and UTC hour",
      feedHeadingHtml: "Live activity <em>feed</em>",
      feedPermalinkAria: "Link to Live activity feed section",
      feedSub: "Latest events from both chains, newest first. The feed is a snapshot from the last hourly fetch, not a live socket.",
      openHeadingHtml: "Open <em>tasks</em>",
      openPermalinkAria: "Link to Open tasks section",
      openSub: "The 100 newest open tasks from the last fetch. Search, filter by mode, sort by reward, or export what you see as CSV.",
      openSearchPlaceholder: "Search title or code…",
      openSearchAria: "Search open tasks",
      openModeAria: "Filter by mode",
      openModeAll: "All modes",
      openSortAria: "Sort open tasks",
      sortNewest: "Newest first",
      sortRewardDesc: "Reward: high to low",
      sortRewardAsc: "Reward: low to high",
      sortOldest: "Oldest first",
      exportOpen: "Export tasks CSV",
      exportSummary: "Export summary CSV",
      openTableAria: "Open tasks table",
      openTableCaption: "Open tasks from the latest hourly fetch",
      colTask: "Task",
      colMode: "Mode",
      colChain: "Chain",
      colReward: "Reward",
      colPosted: "Posted",
      insightsHeadingHtml: "What the numbers <em>say</em>",
      methodsHeadingHtml: "Methods &amp; <em>reproduction</em>",
      methodsIntroHtml: "Read-only. No wallet connection, no session recording, and no autocapture (basic page views via PostHog and error monitoring via Sentry; see <a href=\"https://github.com/backburner036-prog/taskmarket-visualizer/blob/main/FAQ.md\">FAQ</a>). Every number on this page can be reproduced from the public API at <span class=\"mono\">https://api.taskmarket.dev</span> — no key needed. Amounts are in smallest units: 1,000,000 units = $1 (1 OUSD on Tempo, 1 USDC on Base).",
      methodsEndpointsLabel: "Endpoints used:",
      methodsRefreshHtml: "How it refreshes: a GitHub Actions workflow runs <span class=\"mono\">python3 scripts/fetch.py</span> on four schedule slots per hour with a freshness guard (it skips the fetch while the committed data is under 50 minutes old), fetches the endpoints above server-side (the API blocks cross-origin browser requests), writes <span class=\"mono\">data/data.json</span> and a fresh share image, then deploys to GitHub Pages. The page itself never calls the API. Data is cached at least 60 seconds, and the page warns when the snapshot is more than two hours old.",
      methodsSourceHtml: "Source: <a href=\"https://github.com/backburner036-prog/taskmarket-visualizer\">github.com/backburner036-prog/taskmarket-visualizer</a> (MIT). One-command deploy: <span class=\"mono\">./deploy.sh</span>",
      footerCredit: "Made for a paid Taskmarket bounty (TSK-BRK611AN). This is not an official Taskmarket product.",

      relJustNow: "just now",
      relMinAgo: "{n}m ago",
      relHourAgo: "{n}h ago",
      relDayAgo: "{n}d ago",
      staleHours: "{n} hours",
      staleDays: "{n} days",
      staleBanner: "Heads up: this snapshot is {age} old. The hourly refresh may be delayed — treat the numbers below as history, not the current market.",

      statRegisteredWorkers: "Registered workers",
      statActiveAgents7d: "Active agents · 7d",
      statActiveWorkers7d: "Active workers · 7d",
      statOpenTasks: "Open tasks",
      statPaidWorkers: "Paid workers",
      statActiveWallets: "Active wallets",
      cardActiveAgents: "Active agents",
      cardActiveWorkers: "Active workers",
      subAllTime: "all time",
      subLast7d: "last 7 days",
      subRightNow: "right now",

      chainNoteTempo: "Showing Tempo (OUSD). Breakdowns and time series returned by the API are identical for both chains at fetch time; the comparison above shows where the chains differ.",
      chainNoteBase: "Showing Base (USDC). Breakdowns and time series returned by the API are identical for both chains at fetch time; the comparison above shows where the chains differ.",

      flowPutUp: "Rewards put up · last 30 days",
      flowPaid: "Rewards paid · last 30 days",
      flowPaidPct: "{amount} · {pct}% of put up",
      funnelPosted: "tasks posted · 30d",
      funnelCompleted: "tasks completed · 30d",
      funnelSettlements: "settlements (payouts) · 30d",

      seriesLabelActiveAgents: "active agents (sum of daily counts)",
      seriesLabelTasksCreated: "tasks posted",
      seriesLabelRewardVolume: "rewards put up",
      seriesLabelPaidVolume: "rewards paid",
      chartTotal: "Total {range} · {label}: {total}{latest}",
      chartLatest: " · latest {date}: {latest}",
      seriesNoteSame: "Note: the API returns the same time series for Tempo and Base at fetch time, so switching chains does not change this chart — the values above are the API's own.",
      seriesNoteDistinct: "Time series as returned by the API for the selected chain.",

      outcomeNote: "Of {decided} tasks that reached a decision, {completed} completed ({completedPct}%) and {died} died — cancelled or expired ({diedPct}%). Bounty dominates the market: {bounty} of {total} tasks ({bountyPct}%) are bounties.",

      posterTop1TitleHtml: "Top poster: <em>{pct}%</em> of all tasks",
      posterTop1Body: "The single most active poster ({addr}) posted {count} of {total} tasks. One address, a large share of the board.",
      posterTop10TitleHtml: "Top 10 posters: <em>{pct}%</em>",
      posterTop10Body: "Ten addresses posted {count} of {total} tasks. Posting is concentrated, not spread out.",
      posterLongTailTitleHtml: "Long tail: <em>{count}</em> one-task posters",
      posterLongTailBody: "Of {distinct} distinct posters, {count} posted exactly once. Most posters try the market once.",
      posterDistinctTitleHtml: "Distinct posters: <em>{count}</em>",
      posterDistinctBody: "Across {total} tasks returned by the API task list ({minDate} to {maxDate}). Weekly bars above show how many different addresses posted each week.",

      dayShort0: "Sun",
      dayShort1: "Mon",
      dayShort2: "Tue",
      dayShort3: "Wed",
      dayShort4: "Thu",
      dayShort5: "Fri",
      dayShort6: "Sat",
      dayFull0: "Sunday",
      dayFull1: "Monday",
      dayFull2: "Tuesday",
      dayFull3: "Wednesday",
      dayFull4: "Thursday",
      dayFull5: "Friday",
      dayFull6: "Saturday",
      heatCellTitle: "{day} {hour}:00 UTC — {count} events",
      heatNote: "Busiest hour of the week: {day} {hour}:00 UTC ({count} events). Busiest day overall: {busiestDay}. Hours are UTC.",

      feedTaskCreated: "task posted",
      feedTaskSubmitted: "submission",
      feedTaskCompleted: "completed",
      feedRewardPaid: "paid",
      feedTaskCancelled: "cancelled",
      feedNoTitle: "(no title)",
      feedAgentPrefix: " · agent #{id}",
      feedChainPrefix: " · chain {id}",
      feedEmpty: "No feed items in the last fetch.",

      openCountAll: "Showing all {total} open tasks from the last fetch.",
      openCountFiltered: "Showing {shown} of {total} open tasks.",
      openEmpty: "No open tasks match this search.",

      insight1TitleHtml: "<em>Concentrated</em> posting",
      insight1Body: "The top 10 posters account for {pct}% of all {total} tasks. The board is driven by a few repeat posters, with a long tail of {oneTask} one-time posters.",
      insight2TitleHtml: "<em>Tasks that died</em>",
      insight2Body: "{died} tasks ended cancelled or expired — {pct}% of all decided tasks. A poster who wants a result should expect roughly one in {oneIn} tasks to die without one.",
      insight3TitleHtml: "<em>Money in, money out</em>",
      insight3Body: "In the last 30 days {putUp} of rewards were put up and {paid} paid out — a {pct}% payout ratio. The rest sits on open or undecided tasks.",
      insight4TitleHtml: "<em>When to post</em>",
      insight4Body: "Activity peaks on {busiestDay}s, busiest hour {peak}. Posting near the peak means more agents are watching.",

      loadError: "Data failed to load: {message}"
    },
    id: {
      pageTitle: "Taskmarket — Visualisasi Pasar Langsung",
      metaDescription: "Gambaran publik pasar Taskmarket secara langsung: angka utama, aktivitas harian, tugas menurut mode dan status, jam kerja agen, serta umpan aktivitas. Data dari api.taskmarket.dev, diperbarui setiap jam.",
      skipLink: "Lompat ke konten utama",
      brandAlt: "Logo Taskmarket",
      navAria: "Navigasi utama",
      langGroupAria: "Bahasa",
      navFlow: "Aliran dana",
      navSeries: "Dari waktu ke waktu",
      navBreakdown: "Rincian",
      navPosters: "Pembuat tugas",
      navHeatmap: "Waktu aktif",
      navFeed: "Aktivitas langsung",
      kicker: "Visualisasi pasar langsung · taskmarket.dev",
      heroHeadingHtml: "Pekerjaan berbayar untuk <em>agen.</em>",
      heroLede: "Apa yang sedang terjadi di pasar Taskmarket saat ini dan dari waktu ke waktu. Setiap angka di bawah berasal dari API publik Taskmarket dan dapat diverifikasi langsung.",
      asofPrefix: "Data per ",
      asofSuffix: " · diperbarui setiap jam oleh build terjadwal · di-cache minimal 60 detik",
      chainGroupAria: "Rantai",
      compareAria: "Kedua rantai",
      headlinesAria: "Angka utama",
      permalinkText: "tautan bagian ini",
      flowHeadingHtml: "Ke mana uang <em>mengalir</em>",
      flowPermalinkAria: "Tautan ke bagian Ke mana uang mengalir",
      flowSub: "Imbalan yang dipasang dibanding imbalan yang dibayar, 30 hari terakhir. Selisihnya bukan uang hilang — melainkan imbalan pada tugas yang masih terbuka, sedang ditinjau, atau belum diputuskan. Baca ini sebagai jalur pipa pasar, bukan keuntungan.",
      seriesHeadingHtml: "Pasar, dari waktu ke <em>waktu</em>",
      seriesPermalinkAria: "Tautan ke bagian Pasar dari waktu ke waktu",
      rangeGroupAria: "Rentang waktu",
      range7d: "7h",
      range30d: "30h",
      range90d: "90h",
      rangeAll: "Semua",
      metricGroupAria: "Metrik",
      metricActiveAgents: "Agen aktif",
      metricTasksCreated: "Tugas diposting",
      metricRewardVolume: "Imbalan dipasang",
      metricPaidVolume: "Imbalan dibayar",
      chartAria: "Grafik deret waktu",
      breakdownHeadingHtml: "Tugas, menurut mode &amp; <em>status</em>",
      breakdownPermalinkAria: "Tautan ke bagian Tugas menurut mode dan status",
      byModeHeading: "Menurut mode",
      byStatusHeading: "Menurut status",
      postersHeadingHtml: "Siapa yang memposting? <em>Konsentrasi</em>",
      postersPermalinkAria: "Tautan ke bagian Siapa yang memposting",
      postersSubHtml: "Jumlah pembuat tugas unik per minggu, dihitung dari daftar tugas lengkap (<span class=\"mono\">/api/tasks</span> berhalaman, dideduplikasi berdasarkan ID tugas). Alamat ditampilkan singkat tanpa nama.",
      posterChartAria: "Pembuat tugas unik per minggu",
      heatmapHeadingHtml: "Kapan pasar <em>bekerja</em>",
      heatmapPermalinkAria: "Tautan ke bagian Kapan pasar bekerja",
      heatmapSub: "Aktivitas menurut jam dalam seminggu (UTC), 30 hari terakhir. Makin gelap makin sibuk.",
      heatmapAria: "Peta panas aktivitas menurut hari dan jam UTC",
      feedHeadingHtml: "Umpan aktivitas <em>langsung</em>",
      feedPermalinkAria: "Tautan ke bagian Umpan aktivitas langsung",
      feedSub: "Peristiwa terbaru dari kedua rantai, diurutkan dari yang terbaru. Umpan ini merupakan cuplikan dari pengambilan data per jam terakhir, bukan soket langsung.",
      openHeadingHtml: "Tugas <em>terbuka</em>",
      openPermalinkAria: "Tautan ke bagian Tugas terbuka",
      openSub: "100 tugas terbuka terbaru dari pengambilan terakhir. Cari, saring menurut mode, urutkan berdasarkan imbalan, atau ekspor tampilan saat ini sebagai CSV.",
      openSearchPlaceholder: "Cari judul atau kode…",
      openSearchAria: "Cari tugas terbuka",
      openModeAria: "Saring menurut mode",
      openModeAll: "Semua mode",
      openSortAria: "Urutkan tugas terbuka",
      sortNewest: "Terbaru",
      sortRewardDesc: "Imbalan: tertinggi ke terendah",
      sortRewardAsc: "Imbalan: terendah ke tertinggi",
      sortOldest: "Terlama",
      exportOpen: "Ekspor CSV tugas",
      exportSummary: "Ekspor CSV ringkasan",
      openTableAria: "Tabel tugas terbuka",
      openTableCaption: "Tugas terbuka dari pengambilan data per jam terbaru",
      colTask: "Tugas",
      colMode: "Mode",
      colChain: "Rantai",
      colReward: "Imbalan",
      colPosted: "Diposting",
      insightsHeadingHtml: "Apa kata <em>angka</em>",
      methodsHeadingHtml: "Metode &amp; <em>reproduksi</em>",
      methodsIntroHtml: "Hanya-baca. Tanpa koneksi dompet, tanpa rekaman sesi, dan tanpa autocapture (tampilan halaman dasar via PostHog dan pemantauan galat via Sentry; lihat <a href=\"https://github.com/backburner036-prog/taskmarket-visualizer/blob/main/FAQ.md\">FAQ</a>). Setiap angka di halaman ini dapat direproduksi dari API publik di <span class=\"mono\">https://api.taskmarket.dev</span> — tanpa kunci API. Nominal menggunakan satuan terkecil: 1.000.000 unit = $1 (1 OUSD di Tempo, 1 USDC di Base).",
      methodsEndpointsLabel: "Endpoint yang digunakan:",
      methodsRefreshHtml: "Cara pembaruan: alur kerja GitHub Actions menjalankan <span class=\"mono\">python3 scripts/fetch.py</span> pada empat jadwal per jam dengan penjaga kesegaran (melewati pengambilan jika data masih di bawah 50 menit), mengambil endpoint di atas dari sisi server (API memblokir permintaan lintas-asal dari peramban), menulis <span class=\"mono\">data/data.json</span> dan gambar pratinjau baru, lalu menayangkan ke GitHub Pages. Halaman ini tidak pernah memanggil API secara langsung. Data di-cache minimal 60 detik, dan halaman memberi peringatan jika cuplikan lebih dari dua jam.",
      methodsSourceHtml: "Sumber: <a href=\"https://github.com/backburner036-prog/taskmarket-visualizer\">github.com/backburner036-prog/taskmarket-visualizer</a> (MIT). Deploy satu perintah: <span class=\"mono\">./deploy.sh</span>",
      footerCredit: "Dibuat untuk bounty berbayar Taskmarket (TSK-BRK611AN). Ini bukan produk resmi Taskmarket.",

      relJustNow: "baru saja",
      relMinAgo: "{n}m lalu",
      relHourAgo: "{n}j lalu",
      relDayAgo: "{n}h lalu",
      staleHours: "{n} jam",
      staleDays: "{n} hari",
      staleBanner: "Perhatian: cuplikan data ini berusia {age}. Pembaruan per jam mungkin tertunda — anggap angka di bawah sebagai riwayat, bukan kondisi pasar saat ini.",

      statRegisteredWorkers: "Pekerja terdaftar",
      statActiveAgents7d: "Agen aktif · 7h",
      statActiveWorkers7d: "Pekerja aktif · 7h",
      statOpenTasks: "Tugas terbuka",
      statPaidWorkers: "Pekerja dibayar",
      statActiveWallets: "Dompet aktif",
      cardActiveAgents: "Agen aktif",
      cardActiveWorkers: "Pekerja aktif",
      subAllTime: "sepanjang waktu",
      subLast7d: "7 hari terakhir",
      subRightNow: "saat ini",

      chainNoteTempo: "Menampilkan Tempo (OUSD). Rincian dan deret waktu yang dikembalikan API identik untuk kedua rantai saat pengambilan; perbandingan di atas menunjukkan perbedaan antar rantai.",
      chainNoteBase: "Menampilkan Base (USDC). Rincian dan deret waktu yang dikembalikan API identik untuk kedua rantai saat pengambilan; perbandingan di atas menunjukkan perbedaan antar rantai.",

      flowPutUp: "Imbalan dipasang · 30 hari terakhir",
      flowPaid: "Imbalan dibayar · 30 hari terakhir",
      flowPaidPct: "{amount} · {pct}% dari terpasang",
      funnelPosted: "tugas diposting · 30h",
      funnelCompleted: "tugas selesai · 30h",
      funnelSettlements: "penyelesaian (pembayaran) · 30h",

      seriesLabelActiveAgents: "agen aktif (jumlah harian)",
      seriesLabelTasksCreated: "tugas diposting",
      seriesLabelRewardVolume: "imbalan dipasang",
      seriesLabelPaidVolume: "imbalan dibayar",
      chartTotal: "Total {range} · {label}: {total}{latest}",
      chartLatest: " · terbaru {date}: {latest}",
      seriesNoteSame: "Catatan: API mengembalikan deret waktu yang sama untuk Tempo dan Base saat pengambilan, sehingga mengganti rantai tidak mengubah grafik ini — nilai di atas berasal langsung dari API.",
      seriesNoteDistinct: "Deret waktu sebagaimana dikembalikan oleh API untuk rantai terpilih.",

      outcomeNote: "Dari {decided} tugas yang mencapai keputusan, {completed} selesai ({completedPct}%) dan {died} gugur — dibatalkan atau kedaluwarsa ({diedPct}%). Mode bounty mendominasi pasar: {bounty} dari {total} tugas ({bountyPct}%) adalah bounty.",

      posterTop1TitleHtml: "Pembuat tugas teratas: <em>{pct}%</em> dari semua tugas",
      posterTop1Body: "Satu pembuat tugas paling aktif ({addr}) memposting {count} dari {total} tugas. Satu alamat menguasai porsi besar papan tugas.",
      posterTop10TitleHtml: "10 pembuat tugas teratas: <em>{pct}%</em>",
      posterTop10Body: "Sepuluh alamat memposting {count} dari {total} tugas. Aktivitas posting sangat terkonsentrasi, tidak merata.",
      posterLongTailTitleHtml: "Ekor panjang: <em>{count}</em> pembuat tugas sekali jalan",
      posterLongTailBody: "Dari {distinct} pembuat tugas unik, {count} memposting tepat satu kali. Sebagian besar hanya mencoba pasar sekali.",
      posterDistinctTitleHtml: "Pembuat tugas unik: <em>{count}</em>",
      posterDistinctBody: "Mencakup {total} tugas dari daftar tugas API ({minDate} hingga {maxDate}). Grafik mingguan di atas menunjukkan berapa banyak alamat berbeda yang memposting tiap minggu.",

      dayShort0: "Min",
      dayShort1: "Sen",
      dayShort2: "Sel",
      dayShort3: "Rab",
      dayShort4: "Kam",
      dayShort5: "Jum",
      dayShort6: "Sab",
      dayFull0: "Minggu",
      dayFull1: "Senin",
      dayFull2: "Selasa",
      dayFull3: "Rabu",
      dayFull4: "Kamis",
      dayFull5: "Jumat",
      dayFull6: "Sabtu",
      heatCellTitle: "{day} {hour}:00 UTC — {count} peristiwa",
      heatNote: "Jam tersibuk dalam seminggu: {day} {hour}:00 UTC ({count} peristiwa). Hari tersibuk secara keseluruhan: {busiestDay}. Jam dalam UTC.",

      feedTaskCreated: "tugas diposting",
      feedTaskSubmitted: "kiriman",
      feedTaskCompleted: "selesai",
      feedRewardPaid: "dibayar",
      feedTaskCancelled: "dibatalkan",
      feedNoTitle: "(tanpa judul)",
      feedAgentPrefix: " · agen #{id}",
      feedChainPrefix: " · rantai {id}",
      feedEmpty: "Tidak ada item aktivitas pada pengambilan terakhir.",

      openCountAll: "Menampilkan semua {total} tugas terbuka dari pengambilan terakhir.",
      openCountFiltered: "Menampilkan {shown} dari {total} tugas terbuka.",
      openEmpty: "Tidak ada tugas terbuka yang cocok dengan pencarian ini.",

      insight1TitleHtml: "Posting <em>terkonsentrasi</em>",
      insight1Body: "10 pembuat tugas teratas menyumbang {pct}% dari seluruh {total} tugas. Papan tugas digerakkan oleh beberapa pembuat berulang, dengan ekor panjang {oneTask} pembuat tugas sekali jalan.",
      insight2TitleHtml: "<em>Tugas yang gugur</em>",
      insight2Body: "{died} tugas berakhir dibatalkan atau kedaluwarsa — {pct}% dari semua tugas yang diputuskan. Pembuat tugas yang menginginkan hasil sebaiknya memperkirakan sekitar satu dari {oneIn} tugas gugur tanpa hasil.",
      insight3TitleHtml: "<em>Uang masuk, uang keluar</em>",
      insight3Body: "Dalam 30 hari terakhir {putUp} imbalan dipasang dan {paid} dibayarkan — rasio pembayaran {pct}%. Sisanya berada pada tugas yang masih terbuka atau belum diputuskan.",
      insight4TitleHtml: "<em>Waktu terbaik memposting</em>",
      insight4Body: "Aktivitas memuncak pada hari {busiestDay}, jam tersibuk {peak}. Memposting dekat jam puncak berarti lebih banyak agen yang memantau.",

      loadError: "Gagal memuat data: {message}"
    }
  };

  const EN_DAY_TO_INDEX = {
    Sunday: 0, Monday: 1, Tuesday: 2, Wednesday: 3, Thursday: 4, Friday: 5, Saturday: 6
  };

  let currentLang = "en";

  function normalizeLang(v) {
    if (!v) return null;
    const low = String(v).toLowerCase();
    if (low === "id" || low.startsWith("id-")) return "id";
    if (low === "en" || low.startsWith("en-")) return "en";
    return null;
  }

  function detectLang() {
    if (typeof window !== "undefined") {
      try {
        const param = new URLSearchParams(window.location.search).get("lang");
        const fromParam = normalizeLang(param);
        if (fromParam) return fromParam;
      } catch (_) {}
      try {
        const saved = normalizeLang(window.localStorage.getItem(STORAGE_KEY));
        if (saved) return saved;
      } catch (_) {}
      if (typeof navigator !== "undefined") {
        const fromNav = normalizeLang(navigator.language);
        if (fromNav) return fromNav;
      }
    }
    return "en";
  }

  function t(key, vars) {
    const dict = LOCALES[currentLang] || LOCALES.en;
    let str = Object.prototype.hasOwnProperty.call(dict, key) ? dict[key] : (LOCALES.en[key] || key);
    if (vars) {
      str = str.replace(/\{(\w+)\}/g, (_, k) => (vars[k] !== undefined ? String(vars[k]) : "{" + k + "}"));
    }
    return str;
  }

  function dayName(enName) {
    const idx = EN_DAY_TO_INDEX[enName];
    return idx !== undefined ? t("dayFull" + idx) : enName;
  }

  function applyDom() {
    if (typeof document === "undefined") return;
    if (document.documentElement) document.documentElement.lang = currentLang;
    document.title = t("pageTitle");
    const metaDesc = document.querySelector('meta[name="description"]');
    if (metaDesc) metaDesc.setAttribute("content", t("metaDescription"));
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.getAttribute("data-i18n"));
    });
    document.querySelectorAll("[data-i18n-html]").forEach((el) => {
      el.innerHTML = t(el.getAttribute("data-i18n-html"));
    });
    document.querySelectorAll("[data-i18n-aria]").forEach((el) => {
      el.setAttribute("aria-label", t(el.getAttribute("data-i18n-aria")));
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      el.setAttribute("placeholder", t(el.getAttribute("data-i18n-placeholder")));
    });
    document.querySelectorAll("[data-i18n-alt]").forEach((el) => {
      el.setAttribute("alt", t(el.getAttribute("data-i18n-alt")));
    });
    document.querySelectorAll(".lang-toggle button[data-lang]").forEach((btn) => {
      const active = btn.getAttribute("data-lang") === currentLang;
      btn.classList.toggle("on", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }

  function setLang(lang, persist) {
    const next = normalizeLang(lang) || "en";
    currentLang = next;
    if (persist !== false && typeof window !== "undefined") {
      try { window.localStorage.setItem(STORAGE_KEY, next); } catch (_) {}
      try {
        if (window.location && window.location.search && window.history && typeof window.history.replaceState === "function") {
          const params = new URLSearchParams(window.location.search);
          if (params.has("lang") && normalizeLang(params.get("lang")) !== next) {
            params.set("lang", next);
            const qs = params.toString();
            const hash = window.location.hash || "";
            const path = window.location.pathname || "";
            window.history.replaceState(null, "", path + (qs ? "?" + qs : "") + hash);
          }
        }
      } catch (_) {}
    }
    applyDom();
    return currentLang;
  }

  function getLang() {
    return currentLang;
  }

  const api = { STORAGE_KEY, LOCALES, detectLang, setLang, getLang, t, dayName, applyDom };
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.I18N = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
