import React, { useEffect, useRef, useState } from "react";
import { useDataApp } from "../../data-app-public.jsx";
import sculpture from "../assets/reading-sculpture.webp";
import { atlasPages, countriesOnPage } from "./atlas-pages.js";
import { worldCountries } from "./world-geography.js";

export function AtlasChapters({ tab }) {
  const { queries } = useDataApp();
  const links = atlasPages[tab].jumps.filter(([, , query]) => !query || queries[query]);
  const ids = links.map(([id]) => id).join(" ");
  const [active, setActive] = useState(links[0][0]);
  useEffect(() => {
    const headings = ids.split(" ").map(id => document.getElementById(id)).filter(Boolean);
    let frame = 0;
    const update = () => {
      const threshold = Math.min(220, window.innerHeight * .3);
      const current = headings.filter(heading => heading.getBoundingClientRect().top <= threshold).at(-1) ?? headings[0];
      if (current) setActive(current.id);
      frame = 0;
    };
    const schedule = () => { if (!frame) frame = requestAnimationFrame(update); };
    update();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
    };
  }, [ids]);
  return <nav className="atlas-chapters" aria-label={`Jump to a section in ${atlasPages[tab].title}`}>
    <span className="atlas-chapters-label">In this view</span>
    <div>{links.map(([id, label]) => <a key={id} href={`#${id}`}
      aria-current={id === active ? "location" : undefined}>{label}</a>)}</div>
  </nav>;
}

export function AtlasPageHeader({ tab }) {
  const { queries } = useDataApp();
  const page = atlasPages[tab];
  const countries = countriesOnPage(tab, queries);
  const featured = tab === "audiobooks";
  const imageCard = featured || !countries.size;
  const [first, ...remainder] = page.title.split(" ");
  const artwork = useRef(null);
  const shift = (x, y) => {
    artwork.current?.style.setProperty("--atlas-shift-x", `${x}px`);
    artwork.current?.style.setProperty("--atlas-shift-y", `${y}px`);
  };
  function followPointer(event) {
    if (!imageCard || event.pointerType !== "mouse" || !matchMedia("(prefers-reduced-motion: no-preference)").matches) return;
    const bounds = event.currentTarget.getBoundingClientRect();
    shift(((event.clientX - bounds.left) / bounds.width - .5) * 10, ((event.clientY - bounds.top) / bounds.height - .5) * 5);
  }
  return <header className={`atlas-page-heading${featured ? " atlas-page-feature" : ""}`}
    onPointerMove={followPointer} onPointerLeave={() => shift(0, 0)}>
    {imageCard && <div ref={artwork} className="atlas-artwork" aria-hidden="true">
      <img src={sculpture} alt="" width="1500" height="844" fetchPriority={featured ? "high" : "auto"} draggable="false" />
    </div>}
    <div className="atlas-page-copy">
      <h1>{first} <em>{remainder.join(" ")}</em></h1>
      <p>{page.summary}</p>
      <div className="atlas-page-actions">
        <a className="atlas-primary-jump" href={`#${page.jumps[0][0]}`}>{page.jumps[0][1]}<span aria-hidden="true">↓</span></a>
        {featured && countries.size > 0 && <span className="atlas-scope-label">{countries.size} countries {page.coverage}</span>}
      </div>
    </div>
    {!imageCard && <figure className="atlas-geography">
      <svg viewBox="0 0 1000 460" aria-hidden="true" focusable="false">
        {worldCountries.map(country => <path key={country.iso3 + country.name} d={country.path}
          className={countries.has(country.iso3) ? "in-scope" : undefined} />)}
      </svg>
      <figcaption><strong>{countries.size}</strong><span>countries {page.coverage}</span></figcaption>
    </figure>}
  </header>;
}
