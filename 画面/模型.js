// 模型の写し。shiome/ の 制御・影響・統合・模擬 と同じ式を、画面の中で動かすために書き直したもの。
// 値は 道具/画面作成.py が書き出した表から受け取り、ここに数値の仮定を置かない。Python との一致は 試験/画面の検査.py が確かめる。
"use strict";

class 模型 {
  constructor(表) {
    Object.assign(this, 表);
    this.国数 = this.国.length;
    this.格 = Array.from({ length: this.格子 }, (_, k) => k / (this.格子 - 1));
    this.出 = this.格.map(x => this.所属(x));
    this.後項 = [0, 1, 2].map(j => [0, 1, 2].map(段 => this.後件.flatMap((行, r) => 行[j] === 段 ? [r] : [])));
    this.W = this.国力の重み.map(力 => this.段階の重み.map((行, i) => 行.map(v => 力[i] * v)));
    this.重 = this.W.map(W => { const 和 = W.map(行 => 行.reduce((a, b) => a + b, 0)), 全 = 和.reduce((a, b) => a + b, 0); return 和.map(v => v / 全); });
    this.源 = this.W.map(W => W[0].map((_, j) => W.reduce((最, 行, i) => 行[j] > W[最][j] ? i : 最, 0)));
    this.平年行動 = this.平年.map(z => this.判断(z));
  }

  所属(x) { return [0, 0.5, 1].map(中 => Math.exp(-((x - 中) ** 2) / (2 * this.幅 ** 2))); }

  // 三つの入力から、軍事支出・言説・制度の増分
  判断(z) {
    const μ = z.map(v => this.所属(v ?? 0.5));
    const 重 = this.前件.map(行 => Math.min(μ[0][行[0]], μ[1][行[1]], μ[2][行[2]]));
    return this.後項.map(段ごと => {
      const 高 = 段ごと.map(番 => 番.reduce((最, r) => Math.max(最, 重[r]), 0));
      let 上 = 0, 下 = 0;
      for (let k = 0; k < this.格子; k++) {
        const 出 = this.出[k];
        const 面 = Math.max(Math.min(高[0], 出[0]), Math.min(高[1], 出[1]), Math.min(高[2], 出[2]));
        上 += 面 * this.格[k]; 下 += 面;
      }
      return 上 / 下;
    });
  }

  知覚(z) {
    const 向 = [z[0], z[1] === null ? null : 1 - z[1], z[2]].filter(v => v !== null);
    return 向.reduce((a, b) => a + b, 0) / 向.length;
  }

  移行(τ) {
    const 引 = [1 - τ, 1 - Math.abs(2 * τ - 1), τ].map(v => v + this.局面.下限);
    return [0, 1, 2].map(i => { const 行 = 引.map((v, j) => v * this.局面.減衰 ** Math.abs(i - j)), 和 = 行.reduce((a, b) => a + b, 0); return 行.map(v => v / 和); });
  }

  一年(状, t) {
    const 行 = 状.z.map(z => this.判断(z)), 重 = this.重[t];
    const 集 = [0, 1, 2].map(k => 行.reduce((a, r, i) => a + 重[i] * r[k], 0));
    const 跡 = 状.跡 ? 状.跡.map((古, k) => { const λ = this.忘却[k][集[k] >= 古 ? 0 : 1]; return λ * 古 + (1 - λ) * 集[k]; }) : 集;
    const 圧 = 状.z.reduce((a, z, i) => a + 重[i] * this.知覚(z), 0);
    const τ = 1 / (1 + Math.exp(-this.傾き / 2 * (跡.reduce((a, b) => a + b, 0) / 3 + 圧 - 1)));
    const P = this.移行(τ);
    return { z: 状.z, 行, 跡, τ, π: [0, 1, 2].map(j => 状.π.reduce((a, p, i) => a + p * P[i][j], 0)) };
  }

  翌年(z, 行, t, 平, 母) {
    const ずれ = 行.map((r, i) => r.map((v, k) => v - this.平年行動[i][k])), W = this.W[t];
    const 押 = ずれ.map(d => d.reduce((a, v, k) => a + v * this.成分[k], 0)), 切 = v => Math.min(1, Math.max(0, v));
    return z.map((v, j) => {
      const 圧 = 押.reduce((a, d, i) => a + d * W[i][j], 0);
      return [切(v[0] + 母[2] * 圧 - 母[0] * (v[0] - 平[j][0])),
              v[1] === null ? null : 切(v[1] + 母[1] * (平[j][1] - v[1]) - 母[2] * ずれ[this.源[t][j]][1]), v[2]];
    });
  }

  // 2001年から最後の観測年まで。母は［脅威の戻り、信頼の戻り、伝達］
  回顧(母) {
    let 状 = { z: this.観測[0].map((行, i) => 行.map((v, k) => v ?? this.平年[i][k])), 跡: null, π: this.局面.初期 };
    const 路 = [];
    for (let t = 0; t < this.年.length; t++) {
      if (t) 状.z = 状.z.map((行, i) => 行.map((v, k) => { const 観 = this.観測[t][i][k], w = k < 2 ? this.観測の重み : 1; return 観 === null ? v : (1 - w) * v + w * 観; }));
      const 今 = this.一年(状, t);
      路.push(今);
      状 = { z: this.翌年(今.z, 今.行, t, this.平年, 母), 跡: 今.跡, π: 今.π };
    }
    return { 路, 始: 状 };
  }

  // 条 = { 年数, 脅威(k), 保証(k), 改正の年（なければ null） }。k は 0 から
  実験(始, 条, 母) {
    const t = this.年.length - 1, 路 = [];
    let 状 = { ...始, z: 始.z.map(v => [...v]) };
    for (let k = 0; k < 条.年数; k++) {
      if (条.改正の年 !== null && k + 1 >= 条.改正の年) 状.z[this.改正国][2] = this.改正後の浸食;
      const 今 = this.一年(状, t);
      路.push(今);
      const 平 = this.平年.map(([脅, 信]) => [Math.min(1, 脅 * 条.脅威(k)), 信 === null ? null : Math.min(1, 信 * 条.保証(k))]);
      状 = { z: this.翌年(今.z, 今.行, t, 平, 母), 跡: 今.跡, π: 今.π };
    }
    return 路;
  }
}

if (typeof module !== "undefined") module.exports = { 模型 };
