"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { analyze } from "@/lib/api";

export default function Upload() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);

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
      <h1 className="text-2xl font-semibold sm:text-3xl">Assess an information security policy</h1>
      <p className="mt-2 text-slate-600">Checks the written policy against five requirements. It does not certify compliance.</p>
      <label
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files[0]); }}
        className={`mt-6 block cursor-pointer rounded-2xl border-2 border-dashed p-6 text-center transition hover:border-indigo-500 hover:shadow-lg focus-within:border-indigo-600 sm:p-12 ${over ? "border-teal-500 bg-teal-50" : "border-slate-300 bg-white"}`}
      >
        Drop a PDF or TXT file here, or choose one (5 MB maximum)
        <input type="file" accept=".pdf,.txt" className="sr-only" disabled={busy} onChange={(e) => pick(e.target.files?.[0])} />
      </label>
      {file && <p className="mt-3 break-all">{file.name} ({(file.size / 1024).toFixed(1)} KB)</p>}
      {error && <p role="alert" className="mt-3 text-red-700">{error}</p>}
      <button onClick={submit} disabled={!file || busy} className="btn mt-4">
        {busy && <span className="mr-2 inline-block size-4 rounded-full border-2 border-white border-t-transparent align-middle motion-safe:animate-spin" />}
        {busy ? "Analysing…" : "Analyse"}
      </button>
    </>
  );
}
