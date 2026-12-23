// Adaptado do ActivityRibbon (React Bits, https://reactbits.dev): além de uma série única (`data`),
// aceita várias (`series`) desenhadas no mesmo gráfico, com a mesma escala e o mesmo cursor.
import { useEffect, useId, useLayoutEffect, useMemo, useRef, useState } from 'react';
import './ActivityRibbon.css';

const format = new Intl.NumberFormat('pt-BR');
const compact = new Intl.NumberFormat('pt-BR', { notation: 'compact', maximumFractionDigits: 2 });
const percent = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const clamp = (i, n) => Math.max(0, Math.min(n - 1, Math.round(i)));

/* Número grande cujos dígitos rolam quando o valor muda. */
function Readout({ text, index, measure }) {
  const [roll, setRoll] = useState({
    from: { text, index },
    to: { text, index },
    direction: 1,
    position: 0,
    velocity: 0,
  });
  const target = useRef({ text, index });
  const start = useRef(() => {});

  useLayoutEffect(() => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
    const wheel = { from: target.current, to: target.current, direction: 1, position: 0, velocity: 0 };
    let frame = 0;
    let last = 0;
    function settle() {
      cancelAnimationFrame(frame);
      frame = 0;
      wheel.from = wheel.to = target.current;
      wheel.position = wheel.velocity = 0;
      setRoll({ ...wheel });
    }
    function tick(now) {
      const goal = target.current;
      const reverse = (goal.index - wheel.from.index) * wheel.direction < 0;
      const dest = goal.text === wheel.from.text ? 0 : goal.text === wheel.to.text ? 1 : reverse ? -1 : 2;
      const dt = Math.max(0, Math.min((now - last) / 1000, 0.05));
      last = now;
      const rate = dest === 2 || dest === -1 ? 18 : 27;
      const distance = wheel.position - dest;
      const slope = wheel.velocity + rate * distance;
      const decay = Math.exp(-rate * dt);
      wheel.position = dest + (distance + slope * dt) * decay;
      wheel.velocity = (wheel.velocity - rate * slope * dt) * decay;
      if (dest === 2 && wheel.position >= 1) {
        wheel.from = wheel.to;
        wheel.to = goal;
        wheel.position -= 1;
      } else if (dest === -1 && wheel.position <= 0) {
        wheel.to = wheel.from;
        wheel.from = goal;
        wheel.position += 1;
      }
      if ((dest === 0 && wheel.position < 0.002) || (dest === 1 && wheel.position > 0.998)) {
        settle();
        return;
      }
      setRoll({ ...wheel });
      frame = requestAnimationFrame(tick);
    }
    start.current = () => {
      const next = target.current;
      if (reduced.matches) {
        settle();
        return;
      }
      if (frame) {
        if (wheel.position < 0.03 && (next.index - wheel.from.index) * wheel.direction > 0) wheel.to = next;
        return;
      }
      if (next.text === wheel.from.text) {
        wheel.from = next;
        return;
      }
      wheel.direction = next.index >= wheel.from.index ? 1 : -1;
      wheel.to = next;
      last = performance.now();
      frame = requestAnimationFrame(tick);
    };
    reduced.addEventListener('change', settle);
    return () => {
      cancelAnimationFrame(frame);
      reduced.removeEventListener('change', settle);
    };
  }, []);

  useLayoutEffect(() => {
    target.current = { text, index };
    start.current();
  }, [text, index]);

  const before = Array.from(roll.from.text);
  const after = Array.from(roll.to.text);
  const aligned = before.length === after.length;
  const blur = Math.min(1.05, Math.abs(roll.velocity) * 0.072);
  const style = (offset) => {
    const y = (offset - roll.position) * roll.direction;
    return {
      transform: `translateY(${y * 84}%) scaleY(${1 - y * y * 0.15})`,
      opacity: Math.min(1, (1 - Math.abs(y)) * 2.5),
      filter: blur > 0.1 ? `blur(${blur.toFixed(2)}px)` : undefined,
    };
  };

  return (
    <span className="activity-ribbon__number" data-measure={measure}>
      <span className="activity-ribbon__digits">
        {(aligned ? before : [roll.from.text]).map((char, i) => {
          const next = aligned ? after[i] : roll.to.text;
          return (
            <span className="activity-ribbon__glyph" key={i}>
              {char === next ? (
                char
              ) : (
                <>
                  <span className="activity-ribbon__digit" style={style(0)}>{char}</span>
                  <span className="activity-ribbon__ghost" style={style(1)} data-in={next} />
                </>
              )}
            </span>
          );
        })}
      </span>
    </span>
  );
}

/* Topo "redondo" da escala, comum a todas as curvas. */
function scaleTop(lists) {
  const peak = lists.flat().reduce((max, v) => Math.max(v, max), 0) || 1;
  const order = 10 ** Math.floor(Math.log10(peak));
  return Math.ceil(peak / order) * order;
}

function trace(raw, top, rounded) {
  const values = raw.map((v) => Math.max(0, v));
  const last = values.length - 1;
  const y = values.map((v) => 100 - (v / top) * 100);
  const tangent = y.map((v, i) => {
    const left = v - y[i - 1];
    const right = y[i + 1] - v;
    if (i === 0) return right;
    if (i === last) return left;
    return left * right > 0 ? (2 * left * right) / (left + right) : 0;
  });
  const step = 1000 / Math.max(1, last);
  const d = y
    .map((v, i) => {
      if (i === 0) return `M0 ${v}`;
      if (!rounded) return `L${i * step} ${v}`;
      return `C${(i - 2 / 3) * step} ${y[i - 1] + tangent[i - 1] / 3} ${(i - 1 / 3) * step} ${v - tangent[i] / 3} ${i * step} ${v}`;
    })
    .join('');
  const sampleY = (f) => {
    if (last < 1) return y[0] ?? 100;
    const i = Math.min(Math.floor(f * last), last - 1);
    const u = f * last - i;
    if (!rounded) return y[i] + (y[i + 1] - y[i]) * u;
    return y[i] + (y[i + 1] - y[i]) * u * u * (3 - 2 * u) + u * (1 - u) * ((1 - u) * tangent[i] - u * tangent[i + 1]);
  };
  return { d: last === 0 ? `M0 ${y[0]}H1000` : d, sampleY };
}

/**
 * data:   [{ label, value }] — os pontos do eixo; `value` é o número grande (ex.: o total).
 * series: [{ id, name, color, values }] — opcional; uma curva por item, com um valor por ponto de `data`.
 *         Sem `series`, desenha a própria `data` como curva única.
 */
export default function ActivityRibbon({
  data,
  series,
  label,
  unit = '',
  totalLabel = 'total',
  index,
  defaultIndex,
  onIndexChange,
  formatValue = format.format,
  color = '#9280ff',
  width = 388,
  height = 115,
  strokeWidth = 2.25,
  rounded = true,
  showGrid = true,
  showDelta = true,
  showRange = true,
  className = '',
}) {
  const n = data.length;
  const [cursor, setCursor] = useState(defaultIndex ?? Math.max(0, n - 1));
  // Trocou o período: o cursor volta para o ponto mais recente.
  const [size, setSize] = useState(n);
  if (size !== n) {
    setSize(n);
    setCursor(Math.max(0, n - 1));
  }
  const selected = clamp(index ?? cursor, n);
  const [engaged, setEngaged] = useState(false);
  const [activeId, setActiveId] = useState(null);

  const { curves, top } = useMemo(() => {
    const list = series ?? [{ id: 'data', name: label, color, values: data.map((p) => p.value) }];
    const max = scaleTop(list.map((s) => s.values));
    return { curves: list.map((s) => ({ ...s, ...trace(s.values, max, rounded) })), top: max };
  }, [data, series, label, color, rounded]);

  const measure = useMemo(
    () =>
      [...data.map((p) => p.value), ...curves.flatMap((c) => c.values)].reduce((widest, v) => {
        const next = formatValue(v);
        return next.length > widest.length ? next : widest;
      }, ''),
    [data, curves, formatValue],
  );

  const id = useId().replace(/:/g, '');
  const plot = useRef(null);
  const fraction = n > 1 ? selected / (n - 1) : 0.5;
  const progress = useRef(fraction);
  const layoutLabels = useRef(() => {});

  // Os rótulos do eixo somem quando o carimbo do cursor passa por cima.
  useEffect(() => {
    const el = plot.current;
    const stamp = el?.querySelector('[data-stamp]');
    if (!el || !stamp || !showRange) return undefined;
    const ticks = Array.from(el.querySelectorAll('[data-tick]'));
    const resize = () => {
      const plotWidth = el.clientWidth;
      const half = stamp.offsetWidth / 2;
      const boxes = ticks.map((tick) => {
        const left = Number(tick.dataset.tick) * (plotWidth - tick.offsetWidth);
        return { tick, left, right: left + tick.offsetWidth };
      });
      layoutLabels.current = (f) => {
        const x = Math.min(plotWidth - 12, Math.max(12, plotWidth * f));
        for (const { tick, left, right } of boxes) {
          const gap = Math.max(left - x, x - right) - half;
          tick.style.opacity = String(Math.max(0, Math.min(1, (gap - 4) / 12)));
        }
      };
      layoutLabels.current(progress.current);
    };
    const observer = new ResizeObserver(resize);
    [el, stamp, ...ticks].forEach((target) => observer.observe(target));
    resize();
    return () => {
      observer.disconnect();
      layoutLabels.current = () => {};
    };
  }, [n, showRange]);

  // Desliza o cursor (e o ponto de cada curva) até a posição escolhida.
  useEffect(() => {
    const el = plot.current;
    if (!el) return undefined;
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const from = progress.current;
    const duration = still ? 0 : Math.min(260, 80 + Math.abs(from - fraction) * 350);
    let frame = 0;
    const start = performance.now();
    function draw(now) {
      const t = duration ? Math.max(0, Math.min(1, (now - start) / duration)) : 1;
      const f = fraction + (from - fraction) * (1 - t) ** 3;
      progress.current = f;
      layoutLabels.current(f);
      el.style.setProperty('--ac-x', `${f * 100}%`);
      curves.forEach((c, i) => el.style.setProperty(`--ac-y-${i}`, `${c.sampleY(f)}%`));
      if (t < 1 && from !== fraction) frame = requestAnimationFrame(draw);
    }
    draw(start);
    return () => cancelAnimationFrame(frame);
  }, [fraction, curves]);

  const current = data[selected];
  if (!current) return null;

  const active = series ? curves.find((c) => c.id === activeId) : undefined;
  const valueAt = (i) => (active ? active.values[i] : data[i]?.value);

  const choose = (i) => {
    const next = clamp(i, n);
    if (selected === next) return;
    if (index === undefined) setCursor(next);
    onIndexChange?.(next, data[next]);
  };
  const point = (e) => {
    const bounds = e.currentTarget.getBoundingClientRect();
    if (bounds.width) choose(((n - 1) * (e.clientX - bounds.left)) / bounds.width);
  };

  const value = formatValue(valueAt(selected));
  const subject = series ? (active ? active.name : totalLabel) : '';
  const caption = [unit, subject].filter(Boolean).join(' · ');
  const spoken = [
    `${current.label}, ${value} ${caption}`,
    ...(series && !active ? curves.map((c) => `${c.name} ${formatValue(c.values[selected])}`) : []),
  ].join('; ');
  const prev = valueAt(selected - 1);
  const delta = prev > 0 ? ((valueAt(selected) - prev) / prev) * 100 : null;
  const scale = [top, top / 2, 0];
  const labels = [...new Set([0, Math.floor(n / 2), n - 1])];
  const isDim = (c) => Boolean(active) && active.id !== c.id;
  const isFilled = (c) => curves.length === 1 || active?.id === c.id;
  // A curva em destaque é desenhada por último, por cima das outras.
  const layers = curves.map((c, i) => ({ c, i })).sort((a, b) => Number(isFilled(a.c)) - Number(isFilled(b.c)));

  const vars = { '--ac-ink': active?.color ?? color, '--ac-x': `${fraction * 100}%` };
  curves.forEach((c, i) => {
    vars[`--ac-y-${i}`] = `${c.sampleY(fraction)}%`;
  });

  return (
    <div className={`activity-ribbon ${className}`} style={{ width, ...vars }}>
      <div className="activity-ribbon__header">
        <h2 className="activity-ribbon__label">
          <svg
            width="16"
            height="16"
            viewBox="0 0 16 16"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinecap="round"
            aria-hidden="true"
          >
            <path d="M2 12V9m4 3V4m4 8V7m4 5V2" />
          </svg>
          {label}
        </h2>
        {showDelta && delta !== null && (
          <span
            className="activity-ribbon__delta"
            data-up={delta >= 0}
            title={`${percent.format(delta)}% em relação ao ponto anterior`}
          >
            <svg
              width="14"
              height="14"
              viewBox="0 0 16 16"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.65"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
              style={{ transform: delta < 0 ? 'scaleY(-1)' : undefined }}
            >
              <path d={delta === 0 ? 'M2 8h12' : 'M1.5 11.5 6 7l3 3 5.5-6M10 4h4.5v4.5'} />
            </svg>
            {delta > 0 ? '+' : ''}
            {percent.format(delta)}%
          </span>
        )}
      </div>

      <div className="activity-ribbon__line" aria-hidden="true">
        <Readout index={selected} text={value} measure={measure} />
        {caption && <span className="activity-ribbon__unit">{caption}</span>}
      </div>

      <div className="activity-ribbon__chart">
        <div
          role="slider"
          aria-label={label}
          aria-valuetext={spoken}
          aria-valuenow={selected}
          aria-valuemin={0}
          aria-valuemax={n - 1}
          tabIndex={0}
          className="activity-ribbon__plot"
          style={{ height }}
          ref={plot}
          data-engaged={engaged}
          onKeyDown={(e) => {
            const page = Math.max(1, Math.floor(n / 10));
            const map = {
              ArrowLeft: selected - 1,
              ArrowDown: selected - 1,
              ArrowUp: selected + 1,
              ArrowRight: selected + 1,
              Home: 0,
              End: n - 1,
              PageUp: selected + page,
              PageDown: selected - page,
            };
            if (Object.hasOwn(map, e.key)) {
              e.preventDefault();
              choose(map[e.key]);
            }
          }}
          onPointerEnter={(e) => {
            if (e.pointerType === 'mouse') setEngaged(true);
          }}
          onPointerMove={(e) => {
            if (e.pointerType === 'mouse' || e.currentTarget.hasPointerCapture(e.pointerId)) point(e);
          }}
          onPointerDown={(e) => {
            if (!e.isPrimary || e.button !== 0) return;
            e.currentTarget.setPointerCapture(e.pointerId);
            e.currentTarget.focus({ preventScroll: true });
            setEngaged(true);
            point(e);
          }}
          onPointerLeave={(e) => {
            if (!e.currentTarget.hasPointerCapture(e.pointerId)) setEngaged(false);
          }}
          onLostPointerCapture={(e) => {
            if (e.pointerType !== 'mouse' || !e.currentTarget.matches(':hover')) setEngaged(false);
          }}
          onFocus={(e) => {
            if (e.currentTarget.matches(':focus-visible')) setEngaged(true);
          }}
          onBlur={() => setEngaged(false)}
        >
          {showGrid &&
            scale.map((v, i) => (
              <span aria-hidden="true" key={i} className="activity-ribbon__guide" style={{ top: `${i * 50}%` }} />
            ))}
          <svg
            aria-hidden="true"
            className="activity-ribbon__curve"
            viewBox="0 0 1000 100"
            preserveAspectRatio="none"
            fill="none"
          >
            <defs>
              {curves.map((c, i) => (
                <linearGradient key={c.id} id={`${id}-${i}`} x1="0" x2="0" y1="0" y2="100" gradientUnits="userSpaceOnUse">
                  <stop stopColor={c.color} stopOpacity=".4" />
                  <stop offset="1" stopColor={c.color} stopOpacity=".015" />
                </linearGradient>
              ))}
            </defs>
            {layers.map(({ c, i }) => (
              <g key={c.id} data-curve={c.id} className="activity-ribbon__series" data-dim={isDim(c)}>
                <path
                  d={c.d}
                  vectorEffect="non-scaling-stroke"
                  stroke={series ? c.color : 'currentColor'}
                  opacity=".23"
                  strokeWidth={strokeWidth}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <g style={{ clipPath: 'inset(-10% calc(100% - var(--ac-x)) -10% -1%)' }}>
                  {/* Sempre presente, mesmo sem preenchimento: define a caixa usada pelo clip-path. */}
                  <path d={`${c.d}L1000 100H0Z`} fill={isFilled(c) ? `url(#${id}-${i})` : 'none'} />
                  <path
                    d={c.d}
                    vectorEffect="non-scaling-stroke"
                    stroke={c.color}
                    strokeWidth={strokeWidth}
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </g>
              </g>
            ))}
          </svg>
          <div className="activity-ribbon__hairline" aria-hidden="true" />
          {layers.map(({ c, i }) => (
            <div
              key={c.id}
              className="activity-ribbon__point"
              aria-hidden="true"
              data-dim={isDim(c)}
              style={{ '--ac-point': c.color, top: `var(--ac-y-${i})` }}
            />
          ))}
          {showRange &&
            labels.map((i) => {
              const at = n === 1 ? 0.5 : i / (n - 1);
              return (
                <span
                  aria-hidden="true"
                  data-tick={at}
                  className="activity-ribbon__tick"
                  key={i}
                  style={{ left: `${at * 100}%`, transform: `translateX(-${at * 100}%)`, opacity: 0 }}
                >
                  {data[i].label}
                </span>
              );
            })}
          <span data-stamp="" className="activity-ribbon__stamp" aria-hidden="true">
            {current.label}
          </span>
        </div>
        {showGrid && (
          <div className="activity-ribbon__scale" aria-hidden="true">
            {scale.map((v, i) => (
              <span key={i}>{compact.format(v)}</span>
            ))}
          </div>
        )}
      </div>

      {series && (
        <div className="activity-ribbon__legend" role="group" aria-label={`Destacar em ${label}`}>
          {curves.map((c) => (
            <button
              key={c.id}
              type="button"
              className="activity-ribbon__key"
              aria-pressed={active?.id === c.id}
              data-dim={isDim(c)}
              style={{ '--ac-point': c.color }}
              onClick={() => setActiveId(active?.id === c.id ? null : c.id)}
            >
              <span className="activity-ribbon__swatch" aria-hidden="true" />
              {c.name}
              <strong>{formatValue(c.values[selected])}</strong>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
