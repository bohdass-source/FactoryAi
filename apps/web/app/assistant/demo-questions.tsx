const demoQuestions = [
  "Which machines have repeated motor failures?",
  "What does the manual recommend for repeated motor overheating?",
  "M-102 has repeated overheating failures. What should we inspect first according to its history and maintenance documentation?",
];

export function DemoQuestions({ onSelect }: { onSelect: (question: string) => void }) {
  return <div className="demo-questions"><p className="eyebrow">TRY A DEMO QUESTION</p><div>{demoQuestions.map((question) => <button className="question-chip" key={question} onClick={() => onSelect(question)}>{question}</button>)}</div></div>;
}
