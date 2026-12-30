"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { analyze } from "@/lib/api";

export default function Upload() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function pick(f?: File) {
    if (!f || busy) return;
    const problem = !/\.(pdf|txt)$/i.test(f.name) ? "Choose a PDF or TXT file."
      : f.size === 0 ? "This file is empty."
      : f.size > 5 * 1024 * 1024 ? "The file is larger than 5 MB." : "";
    setError(problem);
    setFile(problem ? null : f);
  }

  async function submit() {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      router.push(`/assessments/${(await analyze(file)).id}`);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  return (
    <>
      <h1 className="text-2xl font-semibold">Assess an information security policy</h1>
      <p className="mt-2 text-slate-600">Checks the written policy against five requirements. It does not certify compliance.</p>
      <label
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => { e.preventDefault(); pick(e.dataTransfer.files[0]); }}
        className="mt-6 block cursor-pointer border-2 border-dashed border-slate-400 bg-white p-10 text-center focus-within:border-slate-900"
      >
        Drop a PDF or TXT file here, or choose one (5 MB maximum)
        <input type="file" accept=".pdf,.txt" className="sr-only" disabled={busy} onChange={(e) => pick(e.target.files?.[0])} />
      </label>
      {file && <p className="mt-3">{file.name} ({(file.size / 1024).toFixed(1)} KB)</p>}
      {error && <p role="alert" className="mt-3 text-red-700">{error}</p>}
      <button onClick={submit} disabled={!file || busy} className="mt-4 bg-slate-900 px-5 py-2 text-white disabled:opacity-40">
        {busy ? "Analysing…" : "Analyse"}
      </button>
    </>
  );
}
