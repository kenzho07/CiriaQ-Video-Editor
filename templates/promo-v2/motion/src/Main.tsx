import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont} from '@remotion/google-fonts/Montserrat';
import data from './data.json';

const {fontFamily} = loadFont('normal', {weights: ['600', '800', '900'], subsets: ['latin']});

const FPS = 30;
const W = data.words;
const ws = (i: number) => W[i].s;
const we = (i: number) => W[i].e;
const f = (sec: number) => Math.round(sec * FPS);

const YELLOW = '#FFD60A';
const BLUE = '#3B82FF';
const GREEN = '#2EE59D';
const RED = '#FF4D5E';
const PANEL = 'rgba(9, 17, 38, 0.80)';

const outline = (px: number, color = '#000') => {
  const s: string[] = [];
  for (let a = 0; a < 16; a++) {
    const r = (a / 16) * Math.PI * 2;
    s.push(`${(Math.cos(r) * px).toFixed(1)}px ${(Math.sin(r) * px).toFixed(1)}px 0 ${color}`);
  }
  return s.join(',') + `, 0 ${px * 1.5}px ${px * 2.5}px rgba(0,0,0,0.55)`;
};

// --- timing helpers (relative to the enclosing Sequence) ---
const usePop = (startFrame = 0, damping = 12) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return spring({frame: frame - startFrame, fps, config: {damping, stiffness: 180, mass: 0.6}});
};
const useExit = (dur: number, len = 8) => {
  const frame = useCurrentFrame();
  return interpolate(frame, [dur - len, dur], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
};

const Seq: React.FC<{from: number; to: number; children: React.ReactNode}> = ({from, to, children}) => (
  <Sequence from={f(from)} durationInFrames={Math.max(1, f(to) - f(from))} layout="none">
    {children}
  </Sequence>
);

// --- background: cropped webcam with jump-cut punch-ins and a slow push in the emotional section ---
const Background: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const k = Math.max(0, data.segments.findIndex((s) => t >= s.s && t < s.e));
  let scale = k % 2 ? 1.1 : 1.0;
  if (t < we(2)) scale = 1.14;
  const emoA = ws(85), emoB = we(99);
  if (t >= emoA && t < emoB) scale = interpolate(t, [emoA, emoB], [1.0, 1.12]);
  if (t >= ws(106)) scale = 1.0;
  // impact bump on the hook
  scale += 0.06 * Math.max(0, 1 - frame / 8);
  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: 'black'}}>
      <OffthreadVideo
        src={staticFile('cut.mp4')}
        style={{width: '100%', height: '100%', transform: `scale(${scale})`, transformOrigin: '52% 40%',
          filter: 'contrast(1.08) saturate(1.18) brightness(1.03)'}}
      />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.38) 100%)'}} />
    </AbsoluteFill>
  );
};

const Flash: React.FC<{len?: number}> = ({len = 9}) => {
  const frame = useCurrentFrame();
  return <AbsoluteFill style={{backgroundColor: 'white', opacity: interpolate(frame, [0, len], [0.85, 0], {extrapolateRight: 'clamp'})}} />;
};

const Big: React.FC<{text: string; color?: string; size?: number; top?: number; dur: number; shake?: boolean; slam?: boolean}> = ({
  text, color = 'white', size = 120, top = 90, dur, shake, slam,
}) => {
  const frame = useCurrentFrame();
  const p = usePop(0, slam ? 9 : 12);
  const s = slam ? interpolate(p, [0, 1], [2.4, 1]) : interpolate(p, [0, 1], [0.6, 1]);
  const dx = shake ? Math.sin(frame * 2.3) * 9 * Math.max(0, 1 - frame / 18) : 0;
  return (
    <AbsoluteFill style={{alignItems: 'center', top, opacity: Math.min(p * 2, 1) * useExit(dur, 6)}}>
      <div style={{fontFamily, fontWeight: 900, fontSize: size, color, letterSpacing: 2, textShadow: outline(9),
        transform: `translateX(${dx}px) scale(${s})`, textAlign: 'center', lineHeight: 1.05}}>{text}</div>
    </AbsoluteFill>
  );
};

const TitleReveal: React.FC<{dur: number}> = ({dur}) => {
  const frame = useCurrentFrame();
  const p = usePop(2, 14);
  const exit = useExit(dur, 7);
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: exit}}>
      <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 50%, rgba(5,10,30,0.55), rgba(5,10,30,0.88))', opacity: Math.min(frame / 6, 1)}} />
      <div style={{fontFamily, fontWeight: 800, fontSize: 42, color: YELLOW, letterSpacing: 14, opacity: p, transform: `translateY(${(1 - p) * 20}px)`}}>MEET</div>
      <div style={{display: 'flex', alignItems: 'center', gap: 26, marginTop: 10, transform: `scale(${interpolate(p, [0, 1], [0.7, 1])})`, opacity: p}}>
        <span style={{fontFamily, fontWeight: 900, fontSize: 150, color: 'white', letterSpacing: interpolate(p, [0, 1], [30, 2]), textShadow: '0 10px 40px rgba(0,0,0,0.6)'}}>BOARD READY</span>
        <span style={{fontFamily, fontWeight: 900, fontSize: 120, color: 'white', padding: '6px 30px', borderRadius: 26,
          background: `linear-gradient(135deg, ${BLUE}, #7C3AED)`, boxShadow: `0 0 ${40 + 20 * Math.sin(frame / 4)}px ${BLUE}`}}>AI</span>
      </div>
    </AbsoluteFill>
  );
};

const TopTag: React.FC<{dur: number}> = ({dur}) => {
  const p = usePop(0, 15);
  return (
    <div style={{position: 'absolute', left: 60, top: 56, opacity: useExit(dur), transform: `translateX(${(1 - p) * -500}px)`,
      background: PANEL, borderRadius: 22, padding: '20px 30px', borderLeft: `8px solid ${YELLOW}`, backdropFilter: 'blur(10px)'}}>
      <div style={{fontFamily, fontWeight: 800, fontSize: 26, color: YELLOW, letterSpacing: 6}}>BOARD READY AI</div>
      <div style={{fontFamily, fontWeight: 700, fontSize: 40, color: 'white', marginTop: 4}}>Smart Examination &amp; Review Platform</div>
    </div>
  );
};

const Panel: React.FC<{title: string; dur: number; children: React.ReactNode; width?: number}> = ({title, dur, children, width = 560}) => {
  const p = usePop(0, 15);
  return (
    <div style={{position: 'absolute', right: 60, top: 150, width, opacity: useExit(dur), transform: `translateX(${(1 - p) * 700}px)`,
      background: PANEL, borderRadius: 30, padding: '30px 34px', border: '2px solid rgba(255,255,255,0.12)',
      boxShadow: '0 20px 60px rgba(0,0,0,0.45)', backdropFilter: 'blur(12px)'}}>
      <div style={{fontFamily, fontWeight: 900, fontSize: 30, color: YELLOW, letterSpacing: 6, marginBottom: 18}}>{title}</div>
      {children}
    </div>
  );
};

const CheckItem: React.FC<{text: string; at: number}> = ({text, at}) => {
  const p = usePop(at, 11);
  if (useCurrentFrame() < at) return <div style={{height: 76}} />;
  return (
    <div style={{display: 'flex', alignItems: 'center', gap: 20, height: 76, opacity: Math.min(p * 1.5, 1), transform: `translateX(${(1 - p) * 60}px)`}}>
      <div style={{width: 50, height: 50, borderRadius: 25, background: GREEN, display: 'flex', alignItems: 'center', justifyContent: 'center',
        transform: `scale(${p})`, fontFamily, fontWeight: 900, fontSize: 32, color: '#06281A'}}>✓</div>
      <div style={{fontFamily, fontWeight: 800, fontSize: 40, color: 'white'}}>{text}</div>
    </div>
  );
};

const Card: React.FC<{icon: string; text: string; at: number}> = ({icon, text, at}) => {
  const p = usePop(at, 11);
  if (useCurrentFrame() < at) return <div style={{height: 116}} />;
  return (
    <div style={{display: 'flex', alignItems: 'center', gap: 22, height: 100, marginBottom: 16, padding: '0 22px', borderRadius: 22,
      background: 'rgba(255,255,255,0.08)', border: `2px solid ${BLUE}55`, transform: `scale(${interpolate(p, [0, 1], [0.7, 1])})`, opacity: Math.min(p * 1.5, 1)}}>
      <div style={{fontSize: 54}}>{icon}</div>
      <div style={{fontFamily, fontWeight: 800, fontSize: 38, color: 'white'}}>{text}</div>
    </div>
  );
};

const Chart: React.FC<{start: number; dur: number}> = ({start, dur}) => {
  const frame = useCurrentFrame();
  const rel = (i: number) => f(ws(i)) - f(start);
  const grow = spring({frame, fps: FPS, config: {damping: 16}});
  const weak = frame >= rel(70);
  const imp = spring({frame: frame - rel(73), fps: FPS, config: {damping: 14}});
  const vals = [74, 86, 46, 90, 80];
  const labels = ['A', 'B', 'C', 'D', 'E'];
  const score = frame < rel(73) ? 75 : Math.round(interpolate(imp, [0, 1], [75, 88]));
  const showScore = frame >= rel(65);
  return (
    <Panel title="YOUR PROGRESS" dur={dur}>
      <div style={{display: 'flex', alignItems: 'flex-end', gap: 26, height: 330, padding: '0 10px', borderBottom: '3px solid rgba(255,255,255,0.25)'}}>
        {vals.map((v, i) => {
          const isWeak = i === 2;
          const h = (isWeak ? interpolate(imp, [0, 1], [v, 88]) : v) * 3.2 * grow;
          const color = isWeak && weak ? (imp > 0.5 ? GREEN : RED) : BLUE;
          return (
            <div key={i} style={{flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'flex-end', height: '100%', position: 'relative'}}>
              {isWeak && weak && (
                <div style={{position: 'absolute', top: 330 - h - 44, left: '50%', transform: 'translateX(-50%)', zIndex: 3, fontFamily, fontWeight: 900, fontSize: 22, whiteSpace: 'nowrap', textShadow: outline(3),
                  color: imp > 0.5 ? GREEN : RED}}>{imp > 0.5 ? 'IMPROVED ↑' : 'WEAK AREA'}</div>
              )}
              <div style={{width: '100%', height: h, borderRadius: '12px 12px 0 0', background: color, boxShadow: isWeak && weak ? `0 0 26px ${color}` : 'none'}} />
            </div>
          );
        })}
      </div>
      <div style={{display: 'flex', gap: 26, padding: '10px 10px 0'}}>
        {labels.map((l) => <div key={l} style={{flex: 1, textAlign: 'center', fontFamily, fontWeight: 700, fontSize: 24, color: '#AAB4CF'}}>Topic {l}</div>)}
      </div>
      <div style={{marginTop: 18, height: 60, display: 'flex', alignItems: 'center', gap: 16, opacity: showScore ? 1 : 0}}>
        <div style={{fontFamily, fontWeight: 700, fontSize: 30, color: 'white'}}>SCORE</div>
        <div style={{fontFamily, fontWeight: 900, fontSize: 52, color: score >= 85 ? GREEN : YELLOW}}>{score}%</div>
      </div>
    </Panel>
  );
};

const Journey: React.FC<{dur: number}> = ({dur}) => {
  const frame = useCurrentFrame();
  const p = usePop(0, 13);
  const line = interpolate(frame, [8, 22], [0, 100], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{alignItems: 'center', top: 80, opacity: useExit(dur)}}>
      <div style={{fontFamily, fontWeight: 800, fontSize: 64, color: 'white', textShadow: outline(7), transform: `translateY(${(1 - p) * -40}px)`, opacity: p}}>YOUR BOARD EXAM JOURNEY</div>
      <div style={{position: 'relative', marginTop: 6}}>
        <div style={{fontFamily, fontWeight: 900, fontSize: 110, color: YELLOW, textShadow: outline(9), transform: `scale(${interpolate(p, [0, 1], [0.7, 1])})`}}>STARTS HERE</div>
        <div style={{position: 'absolute', left: 0, bottom: -8, height: 12, width: `${line}%`, background: YELLOW, borderRadius: 6, boxShadow: outline(3)}} />
      </div>
    </AbsoluteFill>
  );
};

const CTA: React.FC<{start: number; dur: number}> = ({start, dur}) => {
  const frame = useCurrentFrame();
  const rel = (i: number) => f(ws(i)) - f(start);
  const p = usePop(3, 14);
  const p2 = usePop(rel(110), 11);
  const p3 = usePop(rel(113), 11);
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: useExit(dur, 6)}}>
      <AbsoluteFill style={{background: 'linear-gradient(160deg, rgba(8,14,40,0.90), rgba(30,20,80,0.85))', opacity: Math.min(frame / 10, 1)}} />
      <div style={{display: 'flex', alignItems: 'center', gap: 26, transform: `scale(${interpolate(p, [0, 1], [0.6, 1])})`, opacity: p}}>
        <span style={{fontFamily, fontWeight: 900, fontSize: 140, color: 'white'}}>BOARD READY</span>
        <span style={{fontFamily, fontWeight: 900, fontSize: 112, color: 'white', padding: '6px 30px', borderRadius: 26,
          background: `linear-gradient(135deg, ${BLUE}, #7C3AED)`, boxShadow: `0 0 50px ${BLUE}`}}>AI</span>
      </div>
      {frame >= rel(110) && (
        <div style={{marginTop: 40, fontFamily, fontWeight: 900, fontSize: 64, color: '#111', background: YELLOW, padding: '14px 46px', borderRadius: 60,
          transform: `scale(${p2})`}}>GET EXAM READY</div>
      )}
      {frame >= rel(113) && (
        <div style={{marginTop: 30, fontFamily, fontWeight: 800, fontSize: 46, color: 'white', letterSpacing: 8, opacity: p3, transform: `translateY(${(1 - p3) * 30}px)`}}>
          BE BOARD READY <span style={{color: GREEN}}>✓</span></div>
      )}
    </AbsoluteFill>
  );
};

const SeeYa: React.FC<{dur: number}> = ({dur}) => {
  const frame = useCurrentFrame();
  const p = usePop(0, 9);
  const fade = interpolate(frame, [dur - 9, dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'flex-end', paddingBottom: 170}}>
      <div style={{fontFamily, fontWeight: 900, fontSize: 110, color: YELLOW, textShadow: outline(9), transform: `scale(${p}) rotate(${Math.sin(frame / 3) * 3}deg)`}}>
        SEE YA! <span style={{display: 'inline-block', transform: `rotate(${Math.sin(frame / 2.5) * 20}deg)`}}>👋</span></div>
      <AbsoluteFill style={{backgroundColor: 'black', opacity: fade}} />
    </AbsoluteFill>
  );
};

// --- word-by-word captions ---
const HIDE = new Set<number>([...Array(11).keys(), ...Array.from({length: 19}, (_, i) => 100 + i)]);
const Captions: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  let i = -1;
  for (let k = 0; k < W.length; k++) {
    const next = k + 1 < W.length ? W[k + 1].s : W[k].e + 0.4;
    if (t >= W[k].s && t < Math.min(next, W[k].e + 0.5)) { i = k; break; }
  }
  if (i < 0 || HIDE.has(i)) return null;
  const g = W[i].g;
  const group = W.map((w, k) => ({...w, k})).filter((w) => w.g === g);
  const startF = f(group[0].s);
  const p = spring({frame: frame - startF, fps: FPS, config: {damping: 12, stiffness: 200, mass: 0.5}});
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 70}}>
      <div style={{display: 'flex', gap: 34, transform: `scale(${interpolate(p, [0, 1], [0.82, 1])})`}}>
        {group.map((w) => (
          <span key={w.k} style={{fontFamily, fontWeight: 900, fontSize: 76, textTransform: 'uppercase', textShadow: outline(8),
            color: w.k === i ? YELLOW : 'white', transform: w.k === i ? 'scale(1.1)' : 'none', display: 'inline-block'}}>
            {w.t.replace(/[.,!?]+$/, '')}</span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const Sfx: React.FC<{at: number; src: string; vol?: number}> = ({at, src, vol = 0.35}) => (
  <Sequence from={f(at)} durationInFrames={f(1.5)} layout="none"><Audio src={staticFile(src)} volume={vol} /></Sequence>
);

export const Main: React.FC = () => {
  const end = data.total;
  const ctaEnd = ws(117) - 0.05;
  const checks: [number, string][] = [[29, 'Practice Exam'], [31, 'Multiple Choice'], [34, 'True or False'], [38, 'Exam Simulation'], [41, 'Question Banks']];
  const cards: [number, string, string][] = [[49, '💡', 'Answer Explanations'], [51, '📚', 'Learning Materials'], [54, '🗂️', 'Study Resources']];
  const kw: [number, number, string][] = [[88, ws(90), 'CONFIDENCE'], [90, ws(93), 'KNOWLEDGE'], [97, we(99) + 0.3, 'FUTURE']];
  const listStart = ws(29) - 0.1, listEnd = we(43) + 0.5;
  const cardStart = ws(44), cardEnd = we(60) - 0.05;
  const chartStart = ws(61), chartEnd = we(80) + 0.25;
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <Background />

      <Seq from={0} to={0.4}><Flash /></Seq>
      <Seq from={ws(0)} to={we(2) + 0.12}><Big text="BOARD EXAM NA!" color={YELLOW} size={140} slam dur={f(we(2) + 0.12 - ws(0))} /></Seq>
      <Seq from={ws(3)} to={ws(7)}><Big text="HANDA KA NA BA?" size={120} shake dur={f(ws(7) - ws(3))} /></Seq>
      <Seq from={ws(7)} to={ws(11) - 0.05}><TitleReveal dur={f(ws(11) - 0.05 - ws(7))} /></Seq>
      <Seq from={ws(7)} to={ws(7) + 0.3}><Flash len={7} /></Seq>
      <Seq from={ws(11)} to={we(28) + 0.2}><TopTag dur={f(we(28) + 0.2 - ws(11))} /></Seq>

      <Seq from={listStart} to={listEnd}>
        <Panel title="FEATURES" dur={f(listEnd - listStart)}>
          {checks.map(([i, txt]) => <CheckItem key={i} text={txt} at={f(ws(i)) - f(listStart)} />)}
        </Panel>
      </Seq>
      <Seq from={cardStart} to={cardEnd}>
        <Panel title="LEARN SMARTER" dur={f(cardEnd - cardStart)} width={600}>
          {cards.map(([i, ic, txt]) => <Card key={i} icon={ic} text={txt} at={f(ws(i)) - f(cardStart)} />)}
        </Panel>
      </Seq>
      <Seq from={chartStart} to={chartEnd}><Chart start={chartStart} dur={f(chartEnd - chartStart)} /></Seq>

      <Seq from={ws(81)} to={we(84) + 0.15}><Big text="HINDI LANG BASTA REVIEW" size={84} top={80} dur={f(we(84) + 0.15 - ws(81))} /></Seq>
      {kw.map(([i, to, txt]) => (
        <Seq key={txt} from={ws(i)} to={to}><Big text={txt} color={YELLOW} size={130} top={70} dur={f(to - ws(i))} /></Seq>
      ))}
      <Seq from={ws(100)} to={we(105) + 0.2}><Journey dur={f(we(105) + 0.2 - ws(100))} /></Seq>
      <Seq from={ws(106)} to={ctaEnd}><CTA start={ws(106)} dur={f(ctaEnd - ws(106))} /></Seq>
      <Seq from={ws(106)} to={ws(106) + 0.3}><Flash len={8} /></Seq>
      <Seq from={ws(117)} to={end}><SeeYa dur={f(end - ws(117))} /></Seq>

      <Captions />

      <Sfx at={0} src="boom.wav" vol={0.5} />
      <Sfx at={ws(3)} src="pop.wav" />
      <Sfx at={ws(7) - 0.2} src="whoosh.wav" />
      <Sfx at={ws(11)} src="whoosh.wav" vol={0.2} />
      <Sfx at={listStart - 0.15} src="whoosh.wav" vol={0.25} />
      {checks.map(([i]) => <Sfx key={'d' + i} at={ws(i)} src="ding.wav" vol={0.22} />)}
      <Sfx at={cardStart - 0.15} src="whoosh.wav" vol={0.25} />
      {cards.map(([i]) => <Sfx key={'p' + i} at={ws(i)} src="pop.wav" vol={0.3} />)}
      <Sfx at={chartStart - 0.15} src="whoosh.wav" vol={0.25} />
      <Sfx at={ws(73)} src="rise.wav" vol={0.3} />
      {kw.map(([i]) => <Sfx key={'k' + i} at={ws(i) - 0.1} src="whoosh.wav" vol={0.2} />)}
      <Sfx at={ws(100) - 0.1} src="whoosh.wav" vol={0.25} />
      <Sfx at={ws(106) - 0.15} src="boom.wav" vol={0.4} />
      <Sfx at={ws(110)} src="pop.wav" vol={0.3} />
      <Sfx at={ws(117)} src="pop.wav" vol={0.3} />
    </AbsoluteFill>
  );
};
