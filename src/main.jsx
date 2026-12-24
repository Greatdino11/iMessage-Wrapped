import { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/dm-sans/opsz.css";
import "@fontsource-variable/playfair-display/wght.css";
import "@fontsource-variable/playfair-display/wght-italic.css";
import "@fontsource/dm-mono/latin-400.css";
import "@fontsource/dm-mono/latin-500.css";
import "./styles.css";

// The online demo (`pnpm build:demo`) has no Python service. It shows a report the service made from invented messages.
const DEMO = import.meta.env.MODE === "demo";
const loadDemoReport = () => fetch(DEMO ? "demo-report.json" : "/api/report").then(r => r.json());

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

  useEffect(() => { if (!DEMO) fetch("/api/source").then(r => r.json()).then(setSource).catch(() => setSource({ exists: false })); }, []);
  useEffect(() => { loadDemoReport().then(data => setReport(current => current || data)).catch(() => {}); }, []);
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
    if (DEMO) return "This demo uses invented friends and messages";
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
      const data = await loadDemoReport().catch(() => null);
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
    <nav className="topbar"><button className="wordmark" onClick={() => setScreen("welcome")}>friendship<span>,</span></button><div className="local-pill"><i /> {DEMO ? "invented data" : "local-only"}</div><button className="nav-quiet" onClick={() => setScreen("privacy")}>privacy</button></nav>
    {screen === "welcome" && <Welcome onStart={start} />}
    {screen === "import" && <Import sourceDetail={sourceDetail} source={source} demo={report?.mode === "demo" ? report.summary : null} onDemo={() => chooseAnalysis("demo")} onLive={() => chooseAnalysis("live")} error={liveError} />}
    {screen === "guess" && <Guess demoNames={analysisMode === "demo" ? report?.people.map(person => person.name) : null} onContinue={beginAnalysis} onSkip={() => beginAnalysis([])} />}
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

function Import({ sourceDetail, source, demo, onDemo, onLive, error }) {
  const canUseLive = source?.accessible;
  return <section className="import page-enter">
    <div className="section-kicker">YOUR PRIVATE ARCHIVE</div>
    <h2>Let’s find the<br /><em>patterns.</em></h2>
    <p className="subcopy">We read your Messages database without changing it, then turn the numbers into a report only you can see.</p>
    <div className="source-card">
      <div className="source-icon">⌁</div><div className="source-info"><b>Messages on this Mac</b><span>{sourceDetail}</span></div><div className={`status-dot ${canUseLive ? "ready" : ""}`} />
    </div>
    <div className="import-stat-grid">
      <div><strong>{canUseLive ? "Ready" : demo?.message_count.toLocaleString() ?? "—"}</strong><span>{canUseLive ? "to analyze" : "messages in demo"}</span></div>
      <div><strong>{canUseLive ? "Live" : demo?.conversation_count ?? "—"}</strong><span>{canUseLive ? "private import" : "conversations"}</span></div>
      <div><strong>{canUseLive ? "Local" : demo?.date_range.replace(/[A-Z][a-z]+ /g, "") ?? "—"}</strong><span>{canUseLive ? "processing" : "date range"}</span></div>
    </div>
    {canUseLive ? <button className="primary-btn" onClick={onLive}>Generate my report <span>→</span></button> : <button className="primary-btn" onClick={onDemo}>Explore the demo report <span>→</span></button>}
    {DEMO && <p className="helper">To see your own, <a href="https://github.com/Greatdino11/iMessage-Wrapped#run-it-on-your-mac">run it on your Mac</a>.</p>}
    {!DEMO && !canUseLive && <p className="helper">Want to use your messages? Grant your terminal <b>Full Disk Access</b>, then refresh. <button onClick={onLive}>Try live import</button></p>}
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

function Guess({ demoNames, onContinue, onSkip }) {
  const [guesses, setGuesses] = useState(["", "", ""]);
  return <section className="guess page-enter"><div className="section-kicker"><Sparkle /> BEFORE THE REVEAL</div><h2>Who do you <em>think</em><br />you talked to most?</h2><p>{demoNames ? `In this demo your friends are ${demoNames.slice(0, -1).sort().join(", ")} and ${demoNames.at(-1)}. Pick one.` : "Trust your instinct. We’ll compare it with your actual message patterns in a moment."}</p><div className="guess-inputs">{guesses.map((guess, index) => <label key={index}>#{index + 1}<input value={guess} onChange={event => setGuesses(values => values.map((value, position) => position === index ? event.target.value : value))} placeholder={index === 0 ? "Your predicted #1" : "Another guess"} /></label>)}</div><button className="primary-btn" onClick={() => onContinue(guesses)}>Lock in my guess <span>→</span></button><button className="skip-btn" onClick={onSkip}>Skip straight to the reveal</button></section>;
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
  const guessedRight = predictedPerson?.name === spotlight.name;
  const chartPerson = people.find(person => person.name === chartPersonName) || people[0];
  const chartTimeline = chartPerson?.timeline || report.timeline;
  const peak = chartTimeline.reduce((best, point) => point[1] > best[1] ? point : best, chartTimeline[0]);
  const highestMonth = Math.max(...chartTimeline.map(point => point[1]));
  const slides = [
    <div className="wrapped-slide number-slide purple-slide" key="number"><div className="shape circle-shape" /><span className="slide-kicker">YOUR FRIENDSHIP WRAPPED</span><p className="overline">After analyzing {summary.message_count.toLocaleString?.() || summary.message_count} messages</p><h2>One person<br />appeared <em>more</em><br />than anyone.</h2><div className="number-lockup"><b>#1</b><span>conversation</span></div><h1>{spotlight.name}</h1><p className="slide-note">{spotlight.total_messages?.toLocaleString?.() || "—"} messages · {summary.date_range}</p></div>,
    predictedName
      ? <div className="wrapped-slide compare-slide" key="reality"><div className="shape burst-shape">✦</div><span className="slide-kicker">{guessedRight ? "YOU KNOW YOURSELF" : "YOU WERE WRONG ABOUT YOURSELF"}</span><h2>Your instinct<br />{guessedRight ? "matched" : "met"} the <em>data.</em></h2><div className="guess-card"><small>Your predicted #1</small><b>{predictedName}</b><i>↓</i><small>Your actual #1</small><strong>{spotlight.name}</strong></div><p className="slide-note">{!guessedRight && <>{predictedPerson ? `${predictedPerson.messages} messages with your guess.` : "Your guess isn’t in this report."}<br /></>}{story}</p></div>
      : <div className="wrapped-slide compare-slide" key="story"><div className="shape burst-shape">✦</div><span className="slide-kicker">YOUR STORY, IN A FEW WORDS</span><h2>You and<br /><em>{spotlight.name}.</em></h2><p className="story-text">{story}</p></div>,
    <AwardSlide key="awards" awards={awards.slice(0, 3)} title={<>Not scores.<br /><em>Moments.</em></>} note="Keep going for the unexpected parts." />,
    <AwardSlide key="more-awards" awards={awards.slice(3)} title={<>And a few<br /><em>habits.</em></>} note="These describe how you talk, not how much someone matters." />,
    <div className="wrapped-slide timeline-slide" key="timeline"><span className="slide-kicker">THE SHAPE OF IT</span><label className="story-select">Showing<select value={chartPerson?.name || ""} onChange={event => setChartPersonName(event.target.value)}>{people.map(person => <option key={person.name} value={person.name}>{person.name}</option>)}</select></label><h2>{chartPerson?.name}<br /><em>in chapters.</em></h2><div className="story-chart">{chartTimeline.map(([label, value]) => <div key={label}><i className={label === peak?.[0] ? "active" : ""} style={{ height: `${Math.max(9, value / highestMonth * 100)}%` }} /><span>{label}</span></div>)}</div><p className="slide-note">Your conversation peaked in <b>{peak?.[0]}</b>.</p></div>,
    <div className="wrapped-slide fingerprint-slide" key="fingerprint"><div className="shape corner-shape" /><span className="slide-kicker">THE FRIENDSHIP FINGERPRINT</span><h2>{fingerprint?.name},<br /><em>in rhythm.</em></h2><div className="story-traits">{fingerprint?.traits.map((trait, index) => <div key={trait.label}><span>0{index + 1}</span><b>{trait.label}</b><i><em style={{ width: `${trait.value}%` }} /></i><small>{trait.detail}</small></div>)}</div></div>,
    <div className="wrapped-slide discovery-slide" key="discovery"><div className="shape flower-shape">✦</div><span className="slide-kicker">ONE MORE THING</span><h2>You may have<br /><em>forgotten</em> this.</h2><p className="discovery-name">{discovery?.name}</p><p className="discovery-stat">is your #<b>{discovery?.rank}</b> quiet surprise.</p><p className="slide-note">{discovery?.messages?.toLocaleString?.() || discovery?.messages} messages were sitting in the story all along.</p><button className="story-restart" onClick={onRestart}>Begin again ↻</button></div>
  ];
  useEffect(() => {
    const onKey = event => {
      if (event.target.tagName === "SELECT") return;
      if (event.key === "ArrowRight") setSlide(current => Math.min(slides.length - 1, current + 1));
      if (event.key === "ArrowLeft") setSlide(current => Math.max(0, current - 1));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [slides.length]);
  return <section className="wrapped-deck page-enter"><header className="deck-top"><button className="deck-close" onClick={onRestart}>×</button><div className="deck-progress">{slides.map((_, index) => <i className={index <= slide ? "seen" : ""} key={index} />)}</div><span>{String(slide + 1).padStart(2, "0")} / {String(slides.length).padStart(2, "0")}</span></header><div className="deck-frame">{slides[slide]}</div><footer className="deck-controls"><button onClick={() => setSlide(current => Math.max(0, current - 1))} disabled={!slide}>←</button><button className="deck-next" onClick={() => setSlide(current => current === slides.length - 1 ? 0 : current + 1)}>{slide === slides.length - 1 ? "Replay" : "Next story"} <span>→</span></button></footer></section>;
}

function AwardSlide({ awards, title, note }) {
  return <div className="wrapped-slide award-slide"><span className="slide-kicker">YOUR FRIENDSHIP AWARDS</span><h2>{title}</h2><div className="story-awards">{awards.map((award, index) => <article className={`story-award award-${index}`} key={award.eyebrow}><span>{award.icon}</span><small>{award.eyebrow}</small><b>{award.title}</b><p>{award.detail}</p></article>)}</div><p className="slide-note">{note}</p></div>;
}

function Privacy({ onBack, onClear }) { return <section className="privacy page-enter"><div className="section-kicker">YOUR DATA, YOURS</div><h2>Private by<br /><em>design.</em></h2><div className="privacy-copy"><p>Friendship, Wrapped opens Apple’s Messages database in read-only mode. It never edits the original.</p><p>Every metric, award, timeline, and story is calculated locally on your Mac using deterministic code. There is no AI reading, interpreting, or uploading your messages.</p><p>Your message text stays on this computer. The current report exists only in memory, and you can clear the session whenever you like.</p></div><button className="primary-btn" onClick={onBack}>Back home <span>→</span></button><button className="clear-btn" onClick={onClear}>Clear current report session</button></section> }

// Preserve the root across Vite hot updates so local development stays warning-free.
const root = window.__friendshipWrappedRoot || createRoot(document.getElementById("root"));
window.__friendshipWrappedRoot = root;
root.render(<App />);
