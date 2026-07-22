import { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const steps = ["Finding your longest friendships", "Calculating who starts conversations", "Looking for unexpected comebacks", "Finding the rhythms you return to", "Preparing your Friendship Wrapped"];

function Sparkle() { return <span className="sparkle" aria-hidden="true">✦</span>; }

function App() {
  const [screen, setScreen] = useState("welcome");
  const [source, setSource] = useState(null);
  const [report, setReport] = useState(null);
  const [step, setStep] = useState(0);
  const [liveError, setLiveError] = useState("");
  const [analysisMode, setAnalysisMode] = useState("demo");
  const [predictions, setPredictions] = useState([]);

  useEffect(() => { fetch("/api/source").then(r => r.json()).then(setSource).catch(() => setSource({ exists: false })); }, []);
  useEffect(() => { fetch("/api/report").then(r => r.json()).then(data => setReport(current => current || data)).catch(() => {}); }, []);
  useEffect(() => {
    if (screen !== "loading") return;
    setStep(0);
    const timer = window.setInterval(() => setStep(s => {
      if (s >= steps.length - 1) { window.clearInterval(timer); window.setTimeout(() => setScreen("reveal"), 550); return s; }
      return s + 1;
    }), 720);
    return () => window.clearInterval(timer);
  }, [screen]);

  const sourceDetail = useMemo(() => {
    if (!source) return "Looking for Messages…";
    if (source.accessible) return "Messages database ready";
    if (source.exists) return "Found — Full Disk Access needed";
    return "Not found — use demo data instead";
  }, [source]);

  const start = () => setScreen("import");
  const chooseAnalysis = mode => { setLiveError(""); setAnalysisMode(mode); setScreen("guess"); };
  const beginAnalysis = async guesses => {
    setPredictions(guesses.filter(Boolean));
    if (analysisMode === "demo") {
      const data = await fetch("/api/report").then(r => r.json()).catch(() => null);
      if (data) setReport(data);
      setScreen("loading");
      return;
    }
    setLiveError("");
    try {
      const response = await fetch("/api/import", { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error);
      setReport(data.report);
      setScreen("loading");
    } catch (error) { setLiveError(error.message || "Couldn’t access Messages yet."); setScreen("import"); }
  };

  return <main className={`app-shell screen-${screen}`}>
    <nav className="topbar"><button className="wordmark" onClick={() => setScreen("welcome")}>friendship<span>,</span></button><div className="local-pill"><i /> local-only</div><button className="nav-quiet" onClick={() => setScreen("privacy")}>privacy</button></nav>
    {screen === "welcome" && <Welcome onStart={start} />}
    {screen === "import" && <Import sourceDetail={sourceDetail} source={source} onDemo={() => chooseAnalysis("demo")} onLive={() => chooseAnalysis("live")} error={liveError} />}
    {screen === "guess" && <Guess onContinue={beginAnalysis} onSkip={() => beginAnalysis([])} />}
    {screen === "loading" && <Loading step={step} />}
    {screen === "reveal" && report && <Reveal report={report} predictions={predictions} onContinue={() => setScreen("report")} />}
    {screen === "report" && report && <Report report={report} predictions={predictions} onRestart={() => setScreen("welcome")} />}
    {screen === "privacy" && <Privacy onBack={() => setScreen("welcome")} onClear={async () => { await fetch("/api/data", { method: "DELETE" }).catch(() => {}); setReport(null); setScreen("welcome"); }} />}
  </main>;
}

function Welcome({ onStart }) {
  return <section className="welcome page-enter">
    <div className="orb orb-one" /><div className="orb orb-two" /><div className="orb orb-three" />
    <div className="hero-kicker"><Sparkle /> PERSONAL PATTERNS, NOT JUDGMENTS</div>
    <h1>What do your<br /><em>friendships</em> look like<br />in <span>messages?</span></h1>
    <p className="hero-copy">A private, visual reflection on the people you keep close — built from the rhythms of your conversations.</p>
    <button className="primary-btn" onClick={onStart}>Discover your story <span>→</span></button>
    <div className="privacy-flow"><span>Mac</span><b>→</b><span>Analysis</span><b>→</b><span>Report</span><i>☁ never uploaded</i></div>
    <p className="privacy-note"><span className="lock">⌁</span> Your messages stay on this Mac. Always.</p>
    <div className="hero-caption"><span>01</span><b>YOUR FRIENDSHIP, WRAPPED</b><span>2022 — 2026</span></div>
  </section>;
}

function Import({ sourceDetail, source, onDemo, onLive, error }) {
  const canUseLive = source?.accessible;
  return <section className="import page-enter">
    <div className="section-kicker">YOUR PRIVATE ARCHIVE</div>
    <h2>Let’s find the<br /><em>patterns.</em></h2>
    <p className="subcopy">We read your Messages database without changing it, then turn the numbers into a report only you can see.</p>
    <div className="source-card">
      <div className="source-icon">⌁</div><div className="source-info"><b>Messages on this Mac</b><span>{sourceDetail}</span></div><div className={`status-dot ${canUseLive ? "ready" : ""}`} />
    </div>
    <div className="import-stat-grid">
      <div><strong>{canUseLive ? "Ready" : "47,293"}</strong><span>{canUseLive ? "to analyze" : "messages in demo"}</span></div>
      <div><strong>{canUseLive ? "Live" : "36"}</strong><span>{canUseLive ? "private import" : "conversations"}</span></div>
      <div><strong>{canUseLive ? "Local" : "2022—26"}</strong><span>{canUseLive ? "processing" : "date range"}</span></div>
    </div>
    {canUseLive ? <button className="primary-btn" onClick={onLive}>Generate my report <span>→</span></button> : <button className="primary-btn" onClick={onDemo}>Explore the demo report <span>→</span></button>}
    {!canUseLive && <p className="helper">Want to use your messages? Grant your terminal <b>Full Disk Access</b>, then refresh. <button onClick={onLive}>Try live import</button></p>}
    {error && <p className="error-note">{error}</p>}
  </section>;
}

function Loading({ step }) {
  return <section className="loading page-enter">
    <div className="scanner"><div className="scanner-core"><Sparkle /></div><span className="scanner-ring r1" /><span className="scanner-ring r2" /><span className="scanner-ring r3" /></div>
    <div className="loading-copy"><div className="section-kicker">YOUR STORY IS TAKING SHAPE</div><h2>Something is<br /><em>about to surface.</em></h2><p>Analyzing the patterns hidden in your conversations.</p></div>
    <ol className="step-list">{steps.map((label, index) => <li key={label} className={index < step ? "complete" : index === step ? "active" : ""}><i>{index < step ? "✓" : String(index + 1).padStart(2, "0")}</i><span>{label}</span>{index === step && <b>now</b>}</li>)}</ol>
  </section>;
}

function Guess({ onContinue, onSkip }) {
  const [guesses, setGuesses] = useState(["", "", ""]);
  return <section className="guess page-enter"><div className="section-kicker"><Sparkle /> BEFORE THE REVEAL</div><h2>Who do you <em>think</em><br />you talked to most?</h2><p>Trust your instinct. We’ll compare it with your actual message patterns in a moment.</p><div className="guess-inputs">{guesses.map((guess, index) => <label key={index}>#{index + 1}<input value={guess} onChange={event => setGuesses(values => values.map((value, position) => position === index ? event.target.value : value))} placeholder={index === 0 ? "Your predicted #1" : "Another guess"} /></label>)}</div><button className="primary-btn" onClick={() => onContinue(guesses)}>Lock in my guess <span>→</span></button><button className="skip-btn" onClick={onSkip}>Skip straight to the reveal</button></section>;
}

function Reveal({ report, predictions, onContinue }) {
  const { spotlight, discovery, summary } = report;
  const prediction = predictions[0]?.trim();
  const guessedRight = prediction?.toLocaleLowerCase() === spotlight.name.toLocaleLowerCase();
  return <section className="reveal page-enter">
    <div className="reveal-orb" /><div className="section-kicker"><Sparkle /> YOUR FRIENDSHIP STORY BEGINS</div>
    <p className="reveal-eyebrow">After analyzing {summary.message_count.toLocaleString?.() || summary.message_count} messages · {summary.date_range}</p>
    <p className="reveal-lede">One person appeared more than anyone else.</p>
    <p className="reveal-eyebrow">Your #1 conversation</p>
    <h2>{spotlight.name}</h2>
    <p className="reveal-copy">{spotlight.total_messages ? `${spotlight.total_messages.toLocaleString()} messages later,` : "Across years of conversations,"} there’s more to discover than you expected.</p>
    {prediction && <div className={`prediction-result ${guessedRight ? "right" : ""}`}><span>Your predicted #1</span><b>{prediction}</b><i>{guessedRight ? "You called it." : `The data says ${spotlight.name}.`}</i></div>}
    <div className="reveal-discovery"><Sparkle /><span>One surprise is waiting:</span><b>{discovery?.name} appears in your top {discovery?.rank} conversations.</b></div>
    <button className="primary-btn" onClick={onContinue}>Open your Friendship Wrapped <span>→</span></button>
  </section>;
}

function Report({ report, predictions = [], onRestart }) {
  const [slide, setSlide] = useState(0);
  const [chartPersonName, setChartPersonName] = useState(report.spotlight.name);
  const { summary, spotlight, awards = [], fingerprint, discovery, people, story } = report;
  const predictedName = predictions[0]?.trim();
  const predictedPerson = people.find(person => person.name.toLowerCase() === predictedName?.toLowerCase());
  const chartPerson = people.find(person => person.name === chartPersonName) || people[0];
  const chartTimeline = chartPerson?.timeline || report.timeline;
  const peak = chartTimeline.reduce((best, point) => point[1] > best[1] ? point : best, chartTimeline[0]);
  const highestMonth = Math.max(...chartTimeline.map(point => point[1]));
  const slides = [
    <div className="wrapped-slide number-slide purple-slide" key="number"><div className="shape circle-shape" /><span className="slide-kicker">YOUR FRIENDSHIP WRAPPED</span><p className="overline">After analyzing {summary.message_count.toLocaleString?.() || summary.message_count} messages</p><h2>One person<br />appeared <em>more</em><br />than anyone.</h2><div className="number-lockup"><b>#1</b><span>conversation</span></div><h1>{spotlight.name}</h1><p className="slide-note">{spotlight.total_messages?.toLocaleString?.() || "—"} messages · {summary.date_range}</p></div>,
    <div className="wrapped-slide compare-slide" key="reality"><div className="shape burst-shape">✦</div><span className="slide-kicker">YOU WERE WRONG ABOUT YOURSELF</span><h2>Your instinct<br />met the <em>data.</em></h2><div className="guess-card"><small>Your predicted #1</small><b>{predictedName || "No prediction"}</b><i>↓</i><small>Your actual #1</small><strong>{spotlight.name}</strong></div><p className="slide-note">{predictedPerson ? `${predictedPerson.messages} messages with your guess` : "The answer may have surprised you."}<br />{story}</p></div>,
    <div className="wrapped-slide award-slide" key="awards"><span className="slide-kicker">YOUR FRIENDSHIP AWARDS</span><h2>Not scores.<br /><em>Moments.</em></h2><div className="story-awards">{awards.slice(0, 3).map((award, index) => <article className={`story-award award-${index}`} key={award.eyebrow}><span>{award.icon}</span><small>{award.eyebrow}</small><b>{award.title}</b><p>{award.detail}</p></article>)}</div><p className="slide-note">Keep going for the unexpected parts.</p></div>,
    <div className="wrapped-slide timeline-slide" key="timeline"><span className="slide-kicker">THE SHAPE OF IT</span><label className="story-select">Showing<select value={chartPerson?.name || ""} onChange={event => setChartPersonName(event.target.value)}>{people.map(person => <option key={person.name} value={person.name}>{person.name}</option>)}</select></label><h2>{chartPerson?.name}<br /><em>in chapters.</em></h2><div className="story-chart">{chartTimeline.map(([label, value]) => <div key={label}><i className={label === peak?.[0] ? "active" : ""} style={{ height: `${Math.max(9, value / highestMonth * 100)}%` }} /><span>{label}</span></div>)}</div><p className="slide-note">Your conversation peaked in <b>{peak?.[0]}</b>.</p></div>,
    <div className="wrapped-slide fingerprint-slide" key="fingerprint"><div className="shape corner-shape" /><span className="slide-kicker">THE FRIENDSHIP FINGERPRINT</span><h2>{fingerprint?.name},<br /><em>in rhythm.</em></h2><div className="story-traits">{fingerprint?.traits.map((trait, index) => <div key={trait.label}><span>0{index + 1}</span><b>{trait.label}</b><i><em style={{ width: `${trait.value}%` }} /></i><small>{trait.detail}</small></div>)}</div></div>,
    <div className="wrapped-slide discovery-slide" key="discovery"><div className="shape flower-shape">✦</div><span className="slide-kicker">ONE MORE THING</span><h2>You may have<br /><em>forgotten</em> this.</h2><p className="discovery-name">{discovery?.name}</p><p className="discovery-stat">is your #<b>{discovery?.rank}</b> quiet surprise.</p><p className="slide-note">{discovery?.messages?.toLocaleString?.() || discovery?.messages} messages were sitting in the story all along.</p><button className="story-restart" onClick={onRestart}>Begin again ↻</button></div>
  ];
  return <section className="wrapped-deck page-enter"><header className="deck-top"><button className="deck-close" onClick={onRestart}>×</button><div className="deck-progress">{slides.map((_, index) => <i className={index <= slide ? "seen" : ""} key={index} />)}</div><span>{String(slide + 1).padStart(2, "0")} / {String(slides.length).padStart(2, "0")}</span></header><div className="deck-frame">{slides[slide]}</div><footer className="deck-controls"><button onClick={() => setSlide(current => Math.max(0, current - 1))} disabled={!slide}>←</button><button className="deck-next" onClick={() => setSlide(current => current === slides.length - 1 ? 0 : current + 1)}>{slide === slides.length - 1 ? "Replay" : "Next story"} <span>→</span></button></footer></section>;
}

function LegacyReport({ report, predictions = [], onRestart }) {
  const { summary, spotlight, timeline, cards, awards = [], story, discovery, fingerprint, people } = report;
  const [showAllPeople, setShowAllPeople] = useState(false);
  const [sortBy, setSortBy] = useState("overall");
  const [chartPersonName, setChartPersonName] = useState(spotlight.name);
  const primaryPrediction = predictions[0]?.trim();
  const predictedPerson = people.find(person => person.name.toLowerCase() === primaryPrediction?.toLowerCase());
  const chartPerson = people.find(person => person.name === chartPersonName) || people[0];
  const chartTimeline = chartPerson?.timeline?.length ? chartPerson.timeline : timeline;
  const max = Math.max(...chartTimeline.map(item => item[1]));
  const peak = chartTimeline.reduce((best, item) => item[1] > best[1] ? item : best, chartTimeline[0]);
  const sortedPeople = [...people].sort((a, b) => {
    if (sortBy === "name") return a.name.localeCompare(b.name);
    if (sortBy === "balance") return b.balance - a.balance;
    if (sortBy === "overall") return (b.connection_score || 0) - (a.connection_score || 0);
    if (sortBy === "conversation") return (b.conversation_score || 0) - (a.conversation_score || 0);
    if (sortBy === "initiation") return b.initiation - a.initiation;
    if (sortBy === "reply") return a.reply_minutes - b.reply_minutes;
    return Number(b.messages.replaceAll(",", "")) - Number(a.messages.replaceAll(",", ""));
  });
  const visiblePeople = showAllPeople ? sortedPeople : sortedPeople.slice(0, 12);
  return <section className="report page-enter">
    <header className="report-header"><div><div className="section-kicker">YOUR 2026 FRIENDSHIP REPORT</div><h2>It’s all in the<br /><em>rhythm.</em></h2></div><button className="restart" onClick={onRestart}>↻ Start over</button></header>
    <div className="at-a-glance"><span>{summary.message_count.toLocaleString?.() || summary.message_count} messages</span><i /> <span>{summary.conversation_count} conversations</span><i /> <span>{summary.date_range}</span></div>
    <article className="spotlight-card">
      <div className="spotlight-glow" /><div className="spotlight-top"><span><Sparkle /> SPOTLIGHT</span><b>{spotlight.relationship}</b></div>
      <div className="spotlight-main"><div className="avatar hero-avatar">{spotlight.avatar}</div><div><span className="spotlight-person">WITH {spotlight.name}</span><h3>{spotlight.headline}</h3><p>{spotlight.body}</p></div></div>
      <div className="signal-row"><Signal value={`${Math.round(spotlight.sent_ratio * 100)}%`} label="of messages from you" /><Signal value={`${Math.round(spotlight.initiation_ratio * 100)}%`} label="you start conversations" /><Signal value={`${spotlight.reply_minutes} min`} label="typical reply time" /><Signal value={`${spotlight.active_months} mos`} label="of active friendship" /></div>
    </article>
    <section className="story-section"><div className="section-kicker">YOUR STORY, IN A FEW WORDS</div><p>“{story}”</p></section>
    {primaryPrediction && <section className="reality-section"><div><span className="section-kicker">YOU WERE WRONG ABOUT YOURSELF</span><h3>Your guess<br /><em>vs. reality.</em></h3></div><div className="reality-compare"><div><small>Your predicted #1</small><b>{primaryPrediction}</b><span>{predictedPerson ? `${predictedPerson.messages} messages` : "Not found in your included contacts"}</span></div><i>→</i><div className="actual"><small>Your actual #1</small><b>{spotlight.name}</b><span>{spotlight.total_messages?.toLocaleString?.() || "—"} messages</span></div></div></section>}
    <section className="compatibility-section"><div><span className="section-kicker">THE GIVE AND TAKE</span><h3>You & {spotlight.name}</h3><p>Two sides of the same conversation.</p></div><div className="compatibility-grid"><CompareRow label="Messages" you={Math.round(spotlight.sent_ratio * 100)} them={Math.round((1 - spotlight.sent_ratio) * 100)} /><CompareRow label="Initiations" you={Math.round(spotlight.initiation_ratio * 100)} them={Math.round((1 - spotlight.initiation_ratio) * 100)} /><CompareRow label="Reply pace" you={spotlight.your_reply_minutes} them={spotlight.their_reply_minutes} minutes /></div></section>
    <section className="awards-section"><div className="section-kicker">YOUR FRIENDSHIP AWARDS</div><h3>Not rankings.<br /><em>Moments.</em></h3><div className="award-grid">{awards.map(award => <article className={`award-card ${award.tone}`} key={award.eyebrow}><span>{award.icon}</span><small>{award.eyebrow}</small><h4>{award.title}</h4><p>{award.detail}</p></article>)}</div></section>
    {fingerprint && <section className="fingerprint-section"><div><span className="section-kicker">THE FRIENDSHIP FINGERPRINT</span><h3>{fingerprint.name},<br /><em>in rhythm.</em></h3><p>A visual sketch of how this conversation tends to move.</p></div><div className="trait-list">{fingerprint.traits.map((trait, index) => <div className="trait" key={trait.label}><div><span>0{index + 1}</span><b>{trait.label}</b><small>{trait.detail}</small></div><div className="trait-track"><i style={{ width: `${trait.value}%` }} /></div><strong>{trait.value}</strong></div>)}</div></section>}
    <section className="discovery-section"><span><Sparkle /> SHOW ME SOMETHING I DON’T KNOW</span><h3>{discovery?.name} is one of your quiet surprises.</h3><p>They rank #{discovery?.rank} in your saved-contact conversations, with {discovery?.messages?.toLocaleString?.() || discovery?.messages} messages.</p></section>
    <section className="timeline-section"><div className="chart-heading"><div><span className="section-kicker">THE SHAPE OF IT</span><h3>Your year with {chartPerson?.name}</h3></div><label className="chart-select">Showing<select value={chartPerson?.name || ""} onChange={event => setChartPersonName(event.target.value)}>{people.map(person => <option key={person.name} value={person.name}>{person.name}</option>)}</select></label></div><div className="bar-chart">{chartTimeline.map(([label, value]) => <div className="bar-item" key={label}><div className={`bar ${peak && label === peak[0] ? "featured" : ""}`} style={{ height: `${(value / max) * 100}%` }}><span>{value}</span></div><label>{label}</label></div>)}</div><p className="chart-note"><Sparkle /> Your conversation with <b>{chartPerson?.name}</b> was most active in <b>{peak?.[0] || "this period"}</b>.</p></section>
    <section className="replay-section"><span className="section-kicker">FRIENDSHIP REPLAY</span><h3>{chartPerson?.name},<br /><em>over the years.</em></h3><div className="replay-bars">{(chartPerson?.yearly || []).map(([year, value]) => <div key={year}><span>{year}</span><i style={{ width: `${(value / Math.max(...(chartPerson?.yearly || [["", 1]]).map(item => item[1]))) * 100}%` }} /><b>{value.toLocaleString?.() || value}</b></div>)}</div></section>
    <section className="category-section"><div className="section-kicker">THE PEOPLE, IN PATTERNS</div><h3>Every friendship<br />has its <em>own shape.</em></h3><div className="category-grid">{cards.map(card => <article className={`category-card ${card.tone}`} key={card.title}><span className="card-icon">{card.icon}</span><div><small>{card.eyebrow}</small><h4>{card.title}</h4><p>{card.detail}</p></div></article>)}</div></section>
    <section className="people-section"><div><span className="section-kicker">A CLOSER LOOK</span><h3>Friendship<br /><em>rhythms.</em></h3>{report.contact_lookup && <p className="contact-status">The Friendship Rhythm score blends volume, balance, mutual initiation, exchange depth, follow-through, consistency, and longevity. It describes communication patterns—not the value of a person. Only saved Contacts are shown; FaceTime and Baka are excluded. {report.contact_lookup.status}</p>}</div><div className="people-list"><label className="sort-control">Sort contacts<select value={sortBy} onChange={event => setSortBy(event.target.value)}><option value="overall">Friendship Rhythm</option><option value="messages">Most messages</option><option value="conversation">Best conversation patterns</option><option value="balance">Most balanced</option><option value="initiation">You initiate most</option><option value="reply">Fastest replies</option><option value="name">A–Z</option></select></label>{visiblePeople.map((person, index) => <div className="person-row" key={person.name}><span className="avatar">{person.initial}</span><b>{person.name}<small>{sortBy === "overall" ? `#${index + 1} Friendship Rhythm · ${person.connection_score}/100` : sortBy === "conversation" ? `#${index + 1} pattern score · ${person.conversation_score}/100` : `${person.messages} messages · ${person.note}`}</small></b><div className="balance-track"><i style={{ width: `${sortBy === "overall" ? person.connection_score : sortBy === "conversation" ? person.conversation_score : person.balance}%` }} /></div><strong>{sortBy === "overall" ? person.connection_score : sortBy === "conversation" ? person.conversation_score : person.balance}<small>/100</small></strong></div>)}{people.length > 12 && <button className="show-all" onClick={() => setShowAllPeople(value => !value)}>{showAllPeople ? "Show fewer conversations" : `Show all ${people.length} conversations`} <span>↓</span></button>}</div></section>
    <footer className="report-footer"><Sparkle /><h3>Good conversations don’t<br />need a <em>score.</em></h3><p>These are patterns, not verdicts. Your relationships are more than their data.</p><button className="primary-btn" onClick={onRestart}>Explore again <span>→</span></button></footer>
  </section>;
}

function Signal({ value, label }) { return <div className="signal"><strong>{value}</strong><span>{label}</span></div>; }
function CompareRow({ label, you, them, minutes = false }) { const max = Math.max(you, them, 1); return <div className="compare-row"><b>{label}</b><div><span className="you" style={{ width: `${minutes ? (you / max) * 100 : you}%` }} /><i /><span className="them" style={{ width: `${minutes ? (them / max) * 100 : them}%` }} /></div><small>You {you}{minutes ? " min" : "%"} · Them {them}{minutes ? " min" : "%"}</small></div>; }

function Privacy({ onBack, onClear }) { return <section className="privacy page-enter"><div className="section-kicker">YOUR DATA, YOURS</div><h2>Private by<br /><em>design.</em></h2><div className="privacy-copy"><p>Friendship, Wrapped opens Apple’s Messages database in read-only mode. It never edits the original.</p><p>Every metric, award, timeline, and story is calculated locally on your Mac using deterministic code. There is no AI reading, interpreting, or uploading your messages.</p><p>Your message text stays on this computer. The current report exists only in memory, and you can clear the session whenever you like.</p></div><button className="primary-btn" onClick={onBack}>Back home <span>→</span></button><button className="clear-btn" onClick={onClear}>Clear current report session</button></section> }

// Preserve the root across Vite hot updates so local development stays warning-free.
const root = window.__friendshipWrappedRoot || createRoot(document.getElementById("root"));
window.__friendshipWrappedRoot = root;
root.render(<App />);
