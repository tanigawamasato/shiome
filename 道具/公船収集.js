// 海上保安庁の月別資料（PDF）から、接続水域と領海の日数・隻数の計を読み取る。
// https://www.kaiho.mlit.go.jp/mission/senkaku/senkaku.html を開いたブラウザーのコンソールで実行する。
const 配布 = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/4.0.379/";
const pdf = await import(配布 + "pdf.min.mjs");
pdf.GlobalWorkerOptions.workerSrc = 配布 + "pdf.worker.min.mjs";

async function 読む(url) {
  const data = await (await fetch(url)).arrayBuffer();
  const 書 = await pdf.getDocument({ data, cMapUrl: 配布 + "cmaps/", cMapPacked: true }).promise;
  const 字 = [];
  for (let p = 1; p <= 書.numPages; p++) 字.push(...(await (await 書.getPage(p)).getTextContent()).items);
  const 行 = [];
  for (const { str, transform: [, , , , x, y] } of 字.filter((i) => i.str.trim())) {
    const 同 = 行.find((r) => Math.abs(r.y - y) <= 4);
    同 ? 同.字.push([x, str]) : 行.push({ y, 字: [[x, str]] });
  }
  const 文 = 行.sort((a, b) => b.y - a.y).map((r) => r.字.sort((a, b) => a[0] - b[0]).map((c) => c[1]).join("")).join("|").normalize("NFKC").replace(/\s/g, "");
  const 数 = (見出し) => 文.match(new RegExp(見出し + "[;:](\\d+)日[、,]?のべ(\\d+)隻"))?.slice(1) ?? ["?", "?"];
  return [...数("接続水域入域"), ...数("領海侵入\\(接続水域入域の内数\\)")];
}

const 出 = [];
for (const a of document.querySelectorAll('a[href*="data_"][href$=".pdf"]')) {
  出.push([a.href.match(/data_(.+)\.pdf/)[1], ...(await 読む(a.href))].join(" "));
  await new Promise((r) => setTimeout(r, 1000));
}
console.log(出.join(";"));
