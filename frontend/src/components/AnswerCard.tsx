import React from "react";
import { AskResponse, Source } from "../api";

interface AnswerCardProps {
  response: AskResponse;
}

// Corpus files in the knowledge base, mapped to readable titles and the public
// FDA download link, so sources do not show raw S3 paths.
const KNOWN_DOCS: Record<string, { title: string; url: string }> = {
  "data-integrity-cgmp-qa-2018.pdf": {
    title: "Data Integrity and Compliance With Drug CGMP: Q&A (2018)",
    url: "https://www.fda.gov/media/119570/download",
  },
  "part11-scope-application-2003.pdf": {
    title: "Part 11, Electronic Records; Electronic Signatures: Scope and Application (2003)",
    url: "https://www.fda.gov/media/75414/download",
  },
  "process-validation-2011.pdf": {
    title: "Process Validation: General Principles and Practices (2011)",
    url: "https://www.fda.gov/media/71021/download",
  },
  "oos-investigation-rev1-2022.pdf": {
    title: "Investigating Out-of-Specification (OOS) Test Results, Rev. 1 (2022)",
    url: "https://www.fda.gov/media/158416/download",
  },
  "contract-manufacturing-quality-agreements-2016.pdf": {
    title: "Contract Manufacturing Arrangements for Drugs: Quality Agreements (2016)",
    url: "https://www.fda.gov/media/86193/download",
  },
};

export function describeSource(source: Source): { title: string; href: string } {
  const file = source.uri.split("/").pop() ?? "";
  const known = KNOWN_DOCS[file];
  if (known) {
    const href = source.page !== null ? `${known.url}#page=${source.page}` : known.url;
    return { title: known.title, href };
  }
  return { title: source.title, href: source.uri };
}

function SourceItem({ source }: { source: Source }): React.ReactElement {
  const { title, href } = describeSource(source);
  return (
    <li>
      <a href={href} target="_blank" rel="noopener noreferrer">
        {title}
      </a>
      {source.page !== null && <span className="src-page"> (p. {source.page})</span>}
      <span className="src-score"> — relevance: {(source.score * 100).toFixed(0)}%</span>
    </li>
  );
}

export function AnswerCard({ response }: AnswerCardProps): React.ReactElement {
  if (response.refused) {
    return (
      <div className="answer-card refused" role="region" aria-label="Answer">
        <p className="answer-label">Not answered from the guidance</p>
        <p>{response.answer}</p>
      </div>
    );
  }

  return (
    <div className="answer-card" role="region" aria-label="Answer">
      <p className="answer-label">Answer</p>
      <p className="answer-text">{response.answer}</p>
      {response.sources.length > 0 && (
        <section className="sources" aria-label="Sources">
          <h2>Sources</h2>
          <ul>
            {response.sources.map((s, i) => (
              <SourceItem key={i} source={s} />
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
