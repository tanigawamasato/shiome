// 国会会議録検索システムの検索用 API から、六つの語を含む発言を集めて月別に数える。
// https://kokkai.ndl.go.jp/api.html を開いたブラウザーのコンソールで実行する。
// 仕様書の求めに従い、要求は一つずつ、数秒の間隔を置いて送る。
// 最後に、規則を確かめる標本を政府発言から引く。種と発言IDを合わせた SHA-256 の小さい順なので、誰が引いても同じになる。
const 語 = ["専守防衛", "反撃能力", "敵基地攻撃", "武器輸出三原則", "防衛装備移転三原則", "集団的自衛権"];
const 期間 = ["2001-01-01", "2026-12-28"];
const 間隔 = 3500, 件数 = 100, 種 = "20261229", 標本数 = 40;
const 待つ = (ms) => new Promise((r) => setTimeout(r, ms));

const 対象 = new RegExp(語.join("|"));
const 継続 = /変わり(は|が|も)?(ない|ございません|ありません|なく)|変わら(ない|ず|ぬ)|変わりません|変更(は|が|も)?(ない|ございません|ありません|するものでは|を加えるものでは|しない)|変更する考えは|変える(という)?(もの|考え|つもり|気持ち)(では|は)|変えて(いない|おりません|いません)|変わって(いない|おりません|いません)|堅持(?!してきたにも)|(憲法|国際法|国内法|専守防衛|三原則|解釈|政策)[^。]{0,12}の?範囲内(で|に(お|あ)|である)|従来(からの|どおり|の(政府|憲法|方針|考え|立場|見解|基本|解釈)[^。]{0,14}(踏まえ|変え|維持|基づ|従))|一貫して(?!い(ない|ません)|おりません)|いささかも|逸脱する(もの|こと)|これまでどおり|引き続き維持|維持していく|しっかり(と)?守っていく|方針に従(って|い)|専守防衛に徹し/;
const 脅威 = /脅威|安全保障環境(が|は|の)[^。]{0,20}(厳し|変化|悪化)|厳し(い|さ)[^。]{0,12}安全保障環境|挑発|緊迫/;
const 官職 = /大臣|長官|副大臣|政務官|局長|審議官|参事官|部長|次長|課長|統括官|監|官房/;

function 特徴(発言) {
  const 肩書 = 発言.speakerPosition || "", 役割 = 発言.speakerRole || "";
  const 文 = 発言.speech.replace(/\s/g, "").split("。");
  return {
    月: 発言.date.slice(0, 7),
    政府: (官職.test(肩書) || /政府参考人|説明員|政府委員/.test(役割)) && !/^(元|前)/.test(肩書) && !/参考人|公述人/.test(役割),
    継続: 文.some((s) => 対象.test(s) && 継続.test(s)),
    継続_広義: 文.some((s) => 継続.test(s)),
    脅威: 脅威.test(発言.speech),
  };
}

// 標本に見せる抜粋。語を含む文と、その前後の一文。
function 抜粋(文章) {
  const 文 = 文章.replace(/^○[^　]*　/, "").replace(/\s/g, "").split(/(?<=。)/);
  const 要 = new Set(文.flatMap((s, i) => (対象.test(s) ? [i - 1, i, i + 1] : [])));
  return 文.map((s, i) => (要.has(i) ? s : "…")).join("").replace(/…+/g, "…");
}

// 通信が切れても、間を置いて同じ頁から続ける。
async function 取る(q) {
  for (let 回 = 1; ; 回++) {
    try {
      const 応 = await (await fetch(`/api/speech?${q}`)).json();
      if (応.speechRecord || 応.numberOfRecords === 0) return 応;
      throw Error(JSON.stringify(応));
    } catch (e) {
      if (回 >= 60) throw e;
      await 待つ(4 * 間隔);
    }
  }
}

async function 順(ID) {
  const b = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(種 + ID)));
  return [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
}

const 集 = new Map();
for (const w of 語) {
  for (let 次 = 1; 次; ) {
    const 応 = await 取る(new URLSearchParams({ any: w, from: 期間[0], until: 期間[1], startRecord: 次, maximumRecords: 件数, recordPacking: "json" }));
    for (const s of 応.speechRecord ?? []) {
      const x = 特徴(s);
      集.set(s.speechID, x.政府 ? { ...x, 日付: s.date, 話者: s.speaker, 肩書: s.speakerPosition, URL: s.speechURL, 抜粋: 抜粋(s.speech) } : x);
    }
    次 = 応.nextRecordPosition;
    await 待つ(間隔);
  }
}

const 表 = {};
for (const x of 集.values()) {
  const r = (表[x.月] ??= [0, 0, 0, 0, 0, 0, 0]);
  if (x.政府) [1, x.継続, x.継続_広義, x.脅威, x.継続 && x.脅威].forEach((v, i) => (r[i] += +v));
  else { r[5] += 1; r[6] += +x.継続; }
}
console.log(Object.keys(表).sort().map((k) => [k, ...表[k]].join(",")).join("\n"));

// 「専守防衛」だけで 1980–2000 年を集めたときの年別の表（原資料/国会_前期.csv）。
// 問われた発言は、同じ会議のすぐ前の発言が政府以外で、同じ語を含むもの。
const 年表 = {};
for (const [ID, x] of 集) {
  const r = (年表[x.月.slice(0, 4)] ??= [0, 0, 0, 0, 0, 0]);
  if (!x.政府) { r[4] += 1; r[5] += +x.継続; continue; }
  const [, 会議, 番] = ID.match(/^(.*_)(\d+)$/), 前 = 集.get(会議 + String(番 - 1).padStart(番.length, "0"));
  const 問 = !!前 && !前.政府;
  [1, x.継続, 問, x.継続 && 問].forEach((v, i) => (r[i] += +v));
}
console.log(Object.keys(年表).sort().map((k) => [k, ...年表[k]].join(",")).join("\n"));

const 標本 = [];
for (const 値 of [true, false]) {
  const 列 = [];
  for (const [ID, x] of 集) if (x.政府 && x.継続 === 値) 列.push([await 順(ID), ID]);
  標本.push(...列.sort().slice(0, 標本数).map(([, ID]) => ({ 発言ID: ID, 規則: +値, ...集.get(ID) })));
}
console.log(JSON.stringify(標本));
