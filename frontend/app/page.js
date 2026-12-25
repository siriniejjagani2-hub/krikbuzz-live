"use client";

import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
const WS_URL = API_URL.replace(/^http/, "ws");

const panel = "rounded-2xl border border-slate-800 bg-slate-900/80 p-5 sm:p-6";
const primary = "rounded-xl bg-emerald-400 px-4 py-3 font-semibold text-slate-950 hover:bg-emerald-300 disabled:cursor-not-allowed disabled:opacity-40";
const field = "w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-3 text-slate-100 outline-none focus:border-emerald-400";

function ballLabel(ball) {
  return ball.wicket ? "W" : ball.extra_type === "wide" ? "WD" :
    ball.extra_type === "no_ball" ? "NB" : ball.extra_type ? "EX" : ball.runs;
}

function ballColor(ball) {
  return ball.wicket ? "bg-rose-500/20 text-rose-300" :
    ball.extra_type ? "bg-amber-500/15 text-amber-300" :
    ball.runs === 4 || ball.runs === 6 ? "bg-emerald-400/20 text-emerald-300" :
    "bg-slate-800 text-slate-200";
}

export default function Home() {
  const [match, setMatch] = useState(null);
  const [commentary, setCommentary] = useState([]);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState("");

  const [session, setSession] = useState(null);
  const [signup, setSignup] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [messages, setMessages] = useState([]);
  const [leaders, setLeaders] = useState([]);
  const [chatText, setChatText] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [bucket, setBucket] = useState("6-10");
  const nextOver = match ? Math.floor(match.legal_balls / 6) + 2 : 21;
  const openPrediction = Boolean(match && nextOver <= 20 && match.wickets < 10);
  const [authOpen, setAuthOpen] = useState(false);
  const [submitted, setSubmitted] = useState({});
  const predictionKey = match && session ? session.user.id + ":" + match.innings + ":" + nextOver : "";
  const [chatNotice, setChatNotice] = useState("");
  const [askNotice, setAskNotice] = useState("");

  async function api(path, body, token = session?.token) {
    const response = await fetch(`${API_URL}${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers: { "Content-Type": "application/json", ...(token ? {Authorization: `Bearer ${token}`} : {}) },
      ...(body === undefined ? {} : {body: JSON.stringify(body)})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : `Request failed (${response.status})`);
    return data;
  }

  async function act(work) {
    if (busy) return;
    setBusy(true); setNotice("");
    try { await work(); } catch (e) { setNotice(e.message); }
    finally { setBusy(false); }
  }

  useEffect(() => {
    let active = true;
    async function refresh() {
      try {
        const [chat, board] = await Promise.all([
          api("/api/matches/demo/chat"), api("/api/matches/demo/leaderboard")
        ]);
        if (active) { setMessages(prev => Array.from(new Map([...prev, ...chat.messages].map(m => [m.id,m])).values()).sort((a,b)=>a.id-b.id).slice(-50)); setLeaders(board.leaderboard); }
      } catch { /* WebSocket and next refresh can recover. */ }
    }
    refresh();
    const timer = setInterval(refresh, 4000);
    return () => { active = false; clearInterval(timer); };
  }, []);

  useEffect(() => {
    let socket;
    let reconnectTimer;
    let stopped = false;
    let lastSeq = 0;
    let chatSince = 0;
    let historyTimer;
    let currentMatch = null;

    async function loadMatch() {
      try {
        const response = await fetch(`${API_URL}/api/matches`);

        if (!response.ok) {
          throw new Error("Unable to load match");
        }

        const data = await response.json();

        currentMatch = data.matches.find(
          (item) => item.id === "demo"
        );

        if (!currentMatch) {
          throw new Error("Demo match not found");
        }

        if (stopped) return;

        lastSeq = currentMatch.seq;
        setMatch(currentMatch);
        setError("");

        connectWebSocket();
        historyTimer = setInterval(async () => {
          try {
            const res = await fetch(`${API_URL}/api/matches/demo/balls?since=${Math.max(0,lastSeq-20)}`);
            if (!res.ok) return;
            const data = await res.json();
            if (!stopped) setCommentary(prev => Array.from(new Map([...prev,...data.balls].map(b=>[b.seq,b])).values()).sort((a,b)=>b.seq-a.seq).slice(0,15));
          } catch { /* retry on next interval */ }
        }, 4000);

        const historyResponse = await fetch(
          `${API_URL}/api/matches/demo/balls?since=${Math.max(0, lastSeq - 10)}`
        );

        if (historyResponse.ok && !stopped) {
          const history = await historyResponse.json();

          setCommentary((previous) => {
            const combined = [
              ...previous,
              ...history.balls
            ];

            return Array.from(
              new Map(
                combined.map((ball) => [ball.seq, ball])
              ).values()
            )
              .sort((a, b) => b.seq - a.seq)
              .slice(0, 15);
          });
        }
      } catch (err) {
        if (!stopped && !socket) {
          setError("Unable to connect to backend");
          reconnectTimer = setTimeout(loadMatch, 3000);
        }
      }
    }

    function connectWebSocket() {
      if (stopped) return;

      socket = new WebSocket(
        `${WS_URL}/ws?matchId=demo&since=${lastSeq}&chatSince=${chatSince}`
      );

      socket.onopen = () => {
        if (stopped) return;
        setConnected(true);
        setError("");
      };

      socket.onmessage = (event) => {
        if (stopped) return;

        let ball;
        try { ball = JSON.parse(event.data); } catch { return; }

        if (ball.type === "chat") {
          chatSince = Math.max(chatSince, ball.id);
          setMessages(prev => Array.from(new Map([...prev,ball].map(m=>[m.id,m])).values()).sort((a,b)=>a.id-b.id).slice(-50));
          return;
        }
        if (ball.type !== "ball" || ball.seq <= lastSeq) {
          return;
        }

        lastSeq = ball.seq;

        const newInnings =
          ball.innings !== currentMatch.innings;

        const runs =
          (newInnings ? 0 : currentMatch.runs) +
          Number(ball.runs);

        const wickets =
          (newInnings ? 0 : currentMatch.wickets) +
          Number(ball.wicket);

        const legalBalls =
          (newInnings ? 0 : currentMatch.legal_balls) +
          Number(ball.is_legal);

        currentMatch = {
          ...currentMatch,
          innings: ball.innings,
          runs,
          wickets,
          legal_balls: legalBalls,
          seq: ball.seq,
          overs: `${Math.floor(legalBalls / 6)}.${legalBalls % 6}`,
          run_rate:
            legalBalls > 0
              ? Number(((runs * 6) / legalBalls).toFixed(2))
              : 0
        };

        setMatch(currentMatch);

        setCommentary((previous) =>
          [ball, ...previous.filter(
            (item) => item.seq !== ball.seq
          )].sort((a,b)=>b.seq-a.seq).slice(0, 15)
        );
      };

      socket.onerror = () => {
        if (!stopped) setConnected(false);
        socket.close();
      };

      socket.onclose = () => {
        if (stopped) return;

        setConnected(false);

        reconnectTimer = setTimeout(
          connectWebSocket,
          3000
        );
      };
    }

    loadMatch();

    return () => {
      stopped = true;
      clearTimeout(reconnectTimer);
      clearInterval(historyTimer);

      if (socket) {
        socket.close();
      }
    };
  }, []);

  return (
    <div className="min-h-screen bg-[#070e18] text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-800 bg-[#070e18]/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-8">
          <a href="#scores" className="flex items-center gap-3 text-xl font-black tracking-tight">
            <span aria-hidden="true" className="grid h-10 w-10 place-items-center rounded-xl bg-emerald-400 text-xl text-slate-950">K</span>
            <span>Krikbuzz <span className="text-emerald-400">Live</span></span>
          </a>
          <nav className="order-last flex w-full flex-wrap gap-4 text-sm text-slate-300 sm:order-none sm:w-auto sm:gap-6">
            <a className="hover:text-emerald-400" href="#scores">Match centre</a>
            <a className="hover:text-emerald-400" href="#commentary">Commentary</a>
            <a className="hover:text-emerald-400" href="#fan-zone">Predictions</a>
            <a className="hover:text-emerald-400" href="#chat">Fan chat</a>
          </nav>
          {session ? (
            <div className="flex flex-wrap items-center gap-3">
              <span className="text-sm text-emerald-300">{session.user.name} · {session.user.role}</span>
              <button type="button" className="rounded-xl border border-slate-700 px-3 py-2 text-sm hover:bg-slate-800" disabled={busy} onClick={()=>{setSession(null);setAnswer("");setNotice("");setChatNotice("");setAskNotice("");}}>Logout</button>
            </div>
          ) : (
            <button type="button" className={primary} onClick={()=>{setSignup(false);setAuthOpen(!authOpen);setNotice("");}}>Sign in</button>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="mb-2 text-sm font-semibold text-emerald-400">Match centre / International cricket</p>
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Live cricket</h1>
          </div>
          <span aria-live="polite" className={`rounded-full border px-3 py-2 text-xs font-semibold ${connected ? "border-emerald-400/30 bg-emerald-400/10 text-emerald-300" : "border-amber-400/30 bg-amber-400/10 text-amber-300"}`}>
            ● {connected ? "Connected" : "Reconnecting"}
          </span>
        </div>

        {error && <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-rose-300">{error}</p>}
        {notice && <p role="status" className="rounded-xl border border-emerald-400/25 bg-slate-900 px-4 py-3 text-sm text-emerald-200">{notice}</p>}

        {!session && authOpen && (
          <section className={panel} id="account">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-xl font-bold">{signup ? "Create your account" : "Sign in to your account"}</h2>
              <button className="text-slate-400 hover:text-white" type="button" onClick={()=>setAuthOpen(false)} aria-label="Close login">✕</button>
            </div>
            <form className="grid gap-3 sm:grid-cols-2" onSubmit={e=>{e.preventDefault();act(async()=>{const data=await api(`/api/auth/${signup?"signup":"login"}`,{email,password,...(signup?{name}:{})},null);setSession(data);setPassword("");setAuthOpen(false);setNotice("Signed in successfully");});}}>
              {signup && <label className="text-sm text-slate-300 sm:col-span-2">Name<input autoComplete="name" required minLength={2} maxLength={100} value={name} onChange={e=>setName(e.target.value)} className={field+" mt-1"}/></label>}
              <label className="text-sm text-slate-300">Email<input autoComplete="email" required type="email" value={email} onChange={e=>setEmail(e.target.value)} className={field+" mt-1"}/></label>
              <label className="text-sm text-slate-300">Password<input autoComplete={signup?"new-password":"current-password"} required type="password" minLength={signup?8:1} maxLength={128} value={password} onChange={e=>setPassword(e.target.value)} className={field+" mt-1"}/></label>
              <div className="flex flex-wrap items-center gap-4 sm:col-span-2">
                <button disabled={busy} className={primary}>{busy?"Please wait…":signup?"Sign up":"Login"}</button>
                <button type="button" className="text-sm font-medium text-emerald-300 underline" onClick={()=>setSignup(!signup)}>{signup?"Already registered? Login":"Create account"}</button>
              </div>
            </form>
          </section>
        )}

        <section id="scores" className="scroll-mt-32 overflow-hidden rounded-3xl border border-emerald-500/25 bg-gradient-to-br from-[#14352d] via-[#101c29] to-[#111827] p-6 sm:p-9">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-medium text-slate-300">T20-style simulation · Demo match</span>
            <span className="rounded-full bg-emerald-400/15 px-3 py-1 font-semibold text-emerald-300">{connected?"LIVE":"OFFLINE"}</span>
          </div>
          <div className="my-7 grid grid-cols-[1fr_auto_1fr] items-center gap-2 text-center sm:gap-6">
            <div><div className="mx-auto mb-2 grid h-16 w-16 place-items-center rounded-2xl border border-white/10 bg-white/5 text-4xl sm:h-20 sm:w-20" aria-hidden="true">🇮🇳</div><h2 className="text-lg font-bold sm:text-2xl">{match?.team1 || "India"}</h2></div>
            <span className="text-sm font-medium text-slate-400">VS</span>
            <div><div className="mx-auto mb-2 grid h-16 w-16 place-items-center rounded-2xl border border-white/10 bg-white/5 text-4xl sm:h-20 sm:w-20" aria-hidden="true">🇦🇺</div><h2 className="text-lg font-bold sm:text-2xl">{match?.team2 || "Australia"}</h2></div>
          </div>
          <div className="text-center">
            <p className="text-xs font-semibold uppercase tracking-widest text-slate-400">Current simulated innings score</p>
            <div className="my-2 text-5xl font-black tabular-nums tracking-tight text-emerald-300 sm:text-7xl">{match ? match.runs+"/"+match.wickets : "—"}</div>
            <p className="text-sm text-slate-300">Demo innings #{match?.innings ?? "—"} · {connected?"Receiving live updates":"Waiting for live updates"}</p>
          </div>
          <div className="mt-6 grid grid-cols-3 divide-x divide-slate-700 rounded-xl bg-black/20 py-4 text-center">
            {[["Overs",match?.overs],["Run rate",match?.run_rate],["Delivery #",match?.seq]].map(([label,value])=><div key={label} className="px-1"><p className="text-xs text-slate-400">{label}</p><p className="mt-1 text-lg font-bold tabular-nums sm:text-2xl">{value ?? "—"}</p></div>)}
          </div>
          <div className="mt-5 flex flex-wrap items-center gap-2">
            <span className="mr-2 text-xs font-semibold text-slate-400">Recent deliveries</span>
            {commentary.filter(b=>b.innings===match?.innings && b.seq<=match.seq).slice(0,6).reverse().map(b=><span key={b.seq} className={`grid h-9 w-9 place-items-center rounded-full text-xs font-bold ${ballColor(b)}`}>{ballLabel(b)}</span>)}
          </div>
        </section>

        <div className="grid items-start gap-6 lg:grid-cols-[1.3fr_1fr]">
          <section id="commentary" className={panel+" scroll-mt-32"}>
            <div className="mb-4 flex items-center justify-between gap-2">
              <h2 className="text-xl font-bold">Ball-by-ball commentary</h2>
              <span className="text-xs font-medium text-emerald-300">● {connected?"Live":"Offline"}</span>
            </div>
            <p className="mb-4 text-xs text-slate-400">AI-assisted commentary with fallback updates.</p>
            <div className="max-h-[390px] overflow-y-auto pr-2">
              {commentary.length===0 && <p className="py-5 text-sm text-slate-400">Waiting for deliveries…</p>}
              {commentary.map(b=><div key={b.seq} className="flex gap-3 border-b border-slate-800 py-4 last:border-0">
                <span className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl text-sm font-bold ${ballColor(b)}`}>{ballLabel(b)}</span>
                <div className="min-w-0"><p className="mb-1 text-xs font-semibold text-emerald-300">Innings {b.innings} · Over {b.over}, ball {b.ball}</p><p className="break-words text-sm leading-6 text-slate-200">{b.commentary}</p><p className="mt-1 text-xs text-slate-500">Delivery #{b.seq}</p></div>
              </div>)}
            </div>
          </section>
          <section className={panel} id="ask-ai">
            <h2 className="text-xl font-bold"><span className="mr-2 text-emerald-400">✦</span>Ask AI</h2>
            <p className="mt-2 text-sm text-slate-400">Ask a question about the stored match data.</p>
            <div className="my-4 flex flex-wrap gap-2">
              {["What is the current score?","What is the run rate?","Summarize recent deliveries"].map(q=><button key={q} type="button" className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300 hover:border-emerald-400" onClick={()=>setQuestion(q)}>{q}</button>)}
            </div>
            <form className="space-y-3" onSubmit={e=>{e.preventDefault();setAskNotice("");act(async()=>{setAnswer("");try {const data=await api("/api/matches/demo/ask",{question});setAnswer(data.answer);}catch(err){setAskNotice(err.message);}});}}>
              <textarea aria-label="Match question" required maxLength={500} rows={3} value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Ask about this match…" className={field}/>
              <button disabled={!session||busy} className={primary+" w-full"}>Ask AI</button>
            </form>
            {!session && <button type="button" onClick={()=>{setSignup(false);setAuthOpen(true);window.scrollTo({top:0,behavior:"smooth"});}} className="mt-3 text-sm text-emerald-300 underline">Sign in to ask a question</button>}
            {askNotice && <p role="alert" className="mt-3 text-sm text-amber-300">{askNotice}</p>}
            {answer && <p aria-live="polite" className="mt-4 whitespace-pre-wrap break-words rounded-xl border border-emerald-400/20 bg-emerald-400/5 p-4 text-sm leading-6">{answer}</p>}
          </section>
        </div>

        <div id="fan-zone" className="grid scroll-mt-32 gap-6 md:grid-cols-2">
          <section className={panel}>
            <h2 className="text-xl font-bold">Predict the next over</h2>
            <p className="my-3 text-sm text-slate-400">{openPrediction?`Innings ${match.innings} · Over ${nextOver}`:"Waiting for a prediction window"}</p>
            <div className="grid grid-cols-3 gap-2" role="group" aria-label="Predicted runs">
              {["0-5","6-10","11+"].map(b=><button key={b} type="button" aria-pressed={bucket===b} onClick={()=>setBucket(b)} className={`rounded-xl border p-4 text-center transition ${bucket===b?"border-emerald-400 bg-emerald-400/10 text-emerald-300":"border-slate-700 bg-slate-950 text-slate-300 hover:border-emerald-400/50"}`}><span className="block text-xl font-bold">{b}</span><span className="text-xs">runs</span></button>)}
            </div>
            <button disabled={busy||!connected||session?.user.role!=="fan"||!openPrediction||Boolean(submitted[predictionKey])} className={primary+" mt-4 w-full"} onClick={()=>act(async()=>{await api("/api/matches/demo/predictions",{innings:match.innings,over:nextOver,bucket});setSubmitted(prev=>({...prev,[predictionKey]:true}));setNotice("Prediction submitted!");})}>{submitted[predictionKey]?"Prediction submitted":"Submit prediction"}</button>
            <p className="mt-3 text-xs text-slate-400">Exact prediction: 10 points · Adjacent: 3 points. Fan login required.</p>
          </section>
          <section className={panel}>
            <h2 className="text-xl font-bold">Leaderboard</h2>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-sm"><thead className="border-b border-slate-700 text-xs text-slate-400"><tr><th scope="col" className="py-3 text-left">Rank</th><th scope="col" className="py-3 text-left">Fan</th><th scope="col" className="py-3 text-right">Picks</th><th scope="col" className="py-3 text-right">Points</th></tr></thead><tbody>
                {leaders.map(l=><tr key={l.user_id} className="border-b border-slate-800"><td className="py-3 font-semibold">{l.rank===1?"🥇":l.rank===2?"🥈":l.rank===3?"🥉":l.rank}</td><td className="py-3 font-medium">{l.name}</td><td className="py-3 text-right text-slate-400">{l.predictions}</td><td className="py-3 text-right font-bold tabular-nums text-emerald-300">{l.points}</td></tr>)}
              </tbody></table>
              {leaders.length===0 && <p className="py-5 text-sm text-slate-400">No predictions yet.</p>}
            </div>
          </section>
        </div>

        <section id="chat" className={panel+" scroll-mt-32"}>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2"><h2 className="text-xl font-bold">Live fan chat</h2><span className="rounded-full bg-emerald-400/10 px-3 py-1 text-xs text-emerald-300">AI moderated</span></div>
          <div className="max-h-64 min-h-24 space-y-3 overflow-y-auto" role="log" aria-label="Chat messages">
            {messages.length===0 && <p className="text-sm text-slate-400">No messages yet.</p>}
            {messages.map(m=><div key={m.id} className="flex gap-3"><span aria-hidden="true" className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-slate-800 font-bold text-emerald-300">{m.name?.charAt(0)?.toUpperCase()||"F"}</span><div className="min-w-0 rounded-xl bg-slate-800/70 px-4 py-2"><p className="text-xs font-bold text-emerald-300">{m.name}</p><p className="mt-1 break-words text-sm">{m.text}</p></div></div>)}
          </div>
          <form className="mt-4 flex gap-2" onSubmit={e=>{e.preventDefault();setChatNotice("");act(async()=>{try{const m=await api("/api/matches/demo/chat",{text:chatText});setMessages(prev=>Array.from(new Map([...prev,m].map(x=>[x.id,x])).values()).sort((a,b)=>a.id-b.id).slice(-50));setChatText("");}catch(err){setChatNotice(err.message);}});}}>
            <input aria-label="Chat message" maxLength={500} required value={chatText} onChange={e=>setChatText(e.target.value)} placeholder="Write a message…" className={field+" min-w-0 flex-1"}/>
            <button disabled={!session||busy} className={primary}>Send</button>
          </form>
          {chatNotice && <p role="alert" className="mt-3 text-sm text-amber-300">{chatNotice}</p>}
          {!session && <p className="mt-3 text-xs text-slate-400">Sign in to join the conversation.</p>}
        </section>

        {session?.user.role==="admin" && <section className={panel}><h2 className="mb-3 text-xl font-bold">Admin controls</h2><button disabled={busy} className={primary} onClick={()=>act(async()=>{await api("/api/matches/demo/simulate",{});setNotice("Ball simulated successfully");})}>Simulate ball</button></section>}
      </main>
      <footer className="border-t border-slate-800 px-4 py-6 text-center text-xs text-slate-500">Krikbuzz Live · Simulated cricket data</footer>
    </div>
  );
}
