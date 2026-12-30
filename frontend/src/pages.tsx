import { useState, type SubmitEvent } from "react";
import { createRoot } from "react-dom/client";
import { ArrowRight, ArrowUpRight, Copy, Mail, MapPin, Mountain } from "lucide-react";
import { Layout } from "./Layout";
import { NotFound } from "./NotFound";
import "./pages.css";

const contactEmail = "ga6395816@gmail.com";

function About() {
  return (
    <article className="wrap page about">
      <div className="about-cover">
        <img
          src="/photos/D03.jpg"
          srcSet="/photos/D03-960.jpg 960w, /photos/D03.jpg 1920w"
          sizes="(max-width: 1200px) 100vw, 1152px"
          alt="Sunrise over Pokhara beneath the Annapurna range"
          fetchPriority="high"
        />
        <h1>About TripSathi</h1>
        <p>We help travelers plan trips from Kathmandu, one day at a time.</p>
        <span><MapPin aria-hidden="true" /> Pokhara, Nepal</span>
      </div>
      <section className="about-story">
        <div>
          <span className="page-kicker">Why we built TripSathi</span>
          <h2>Where could you go with three days and NPR 20,000?</h2>
        </div>
        <div>
          <p>
            A sunrise in Nagarkot or a walk through Bandipur’s old bazaar? The answer depends on
            how long it takes to get there, who’s coming along and what you want to do.
          </p>
          <p>
            TripSathi brings those details together. Tell us your interests, group size and budget
            to compare destinations, then see how travel, meals, stays and activities fit into each day.
          </p>
          <p>
            We link to price sources and label simulated estimates when we fill a gap.
            Use the amounts in Nepali rupees as a guide and confirm prices and schedules before you go.
          </p>
          <div className="actions">
            <a className="primary" href="/#plan">Plan a trip <ArrowRight /></a>
            <a className="link" href="/contact">Contact us <ArrowUpRight /></a>
          </div>
        </div>
      </section>
    </article>
  );
}

function Postcard() {
  return (
    <figure className="postcard">
      <img src="/photos/D06-960.jpg" alt="Sunlight streaming over the hills at sunset" />
      <figcaption>
        Nagarkot, Nepal
        <span className="postmark" aria-hidden="true">
          <svg viewBox="0 0 84 32" fill="none" stroke="currentColor">
            {[0, 8, 16, 24].map((y) => (
              <path key={y} transform={`translate(0 ${y})`} d="M0 4q10-6 21 0t21 0t21 0t21 0" />
            ))}
          </svg>
          <span><Mountain /></span>
        </span>
      </figcaption>
    </figure>
  );
}

function Contact() {
  const [name, setName] = useState("");
  const [topic, setTopic] = useState("General question");
  const [message, setMessage] = useState("");
  const [notice, setNotice] = useState("");
  const [addressNotice, setAddressNotice] = useState("");

  async function copyAddress() {
    try {
      await navigator.clipboard.writeText(contactEmail);
      setAddressNotice("Email address copied.");
    } catch {
      setAddressNotice("Select the email address and copy it manually.");
    }
  }

  async function prepareDraft(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = [message.trim(), name.trim()].filter(Boolean).join("\n\n");
    if (event.nativeEvent.submitter?.getAttribute("value") === "copy") {
      const form = event.currentTarget;
      try {
        await navigator.clipboard.writeText(body);
        setNotice("Message copied. Paste it into your email and send it to " + contactEmail + ".");
      } catch {
        form.querySelector("textarea")?.select();
        setNotice("Copy the selected message manually and paste it into your email.");
      }
      return;
    }
    setNotice("No draft opened? Copy the message and email it to " + contactEmail + ".");
    const subject = encodeURIComponent("TripSathi · " + topic);
    const content = encodeURIComponent(body.replaceAll("\n", "\r\n"));
    location.href = `mailto:${contactEmail}?subject=${subject}&body=${content}`;
  }

  return (
    <section className="wrap contact">
      <div className="contact-intro">
        <span className="page-kicker">TripSathi</span>
        <h1>Contact us</h1>
        <p>
          Have a question about your itinerary? Tell us what you’re planning, suggest a destination
          or let us know if a price has changed.
        </p>
        <div className="contact-address">
          <a href={`mailto:${contactEmail}`}><Mail aria-hidden="true" />{contactEmail}</a>
          <button type="button" onClick={copyAddress} aria-label="Copy email address" title="Copy email address">
            <Copy />
          </button>
        </div>
        <p role="status">{addressNotice}</p>
      </div>
      <Postcard />
      <form
        className="panel contact-form"
        aria-labelledby="contact-form-title"
        onSubmit={prepareDraft}
        onChange={() => setNotice("")}
      >
        <h2 id="contact-form-title">Write a message</h2>
        <label>
          <span>Your name <small>(optional)</small></span>
          <input
            autoComplete="name"
            maxLength={80}
            placeholder="Your name"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </label>
        <label>
          Topic
          <select value={topic} onChange={(event) => setTopic(event.target.value)}>
            <option>General question</option>
            <option>Itinerary help</option>
            <option>Report a price change</option>
            <option>Suggest a destination</option>
            <option>Technical issue</option>
            <option>Feedback</option>
          </select>
        </label>
        <div>
          <label htmlFor="contact-message">Message</label>
          <textarea
            id="contact-message"
            rows={5}
            placeholder="How can we help?"
            required
            maxLength={1000}
            value={message}
            onChange={({ target }) => {
              target.setCustomValidity(target.value.trim() ? "" : "Please enter a message.");
              setMessage(target.value);
            }}
          />
          <small className="character-count">{message.length} / 1000</small>
        </div>
        <div>
          <p className="draft-note">Your email app will open a draft. Review and send it there.</p>
          <div className="actions">
            <button type="submit" className="primary">Open email app <ArrowUpRight /></button>
            <button type="submit" className="link" value="copy"><Copy /> Copy message</button>
          </div>
          <p role="status">{notice}</p>
        </div>
      </form>
    </section>
  );
}

export function renderPage(path: string) {
  if (path === "/about") document.title = "TripSathi · About us";
  if (path === "/contact") document.title = "TripSathi · Contact us";
  createRoot(document.getElementById("root")!).render(
    <Layout>
      <main id="main-content" tabIndex={-1}>
        {path === "/about" ? <About /> : path === "/contact" ? <Contact /> : <NotFound />}
      </main>
    </Layout>,
  );
}
