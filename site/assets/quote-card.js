/* 摘金句分享卡：七种样式 × 竖版 1080×1440 / 方图 1080×1080，导出按 2 倍像素比。
   字体只用站内 BookSong（heading 700 / serif 400 子集），绘制前等字体加载完。
   保存：电脑上复制图片到剪贴板；手机上调起系统分享，不支持时弹出大图提示长按保存。 */
(() => {
  const URL_TEXT = 'zhanjue.github.io/maoxuan'
  const PLANTS = ['banner-kuangye-pyramid', 'banner-kuangye-works', 'banner-kuangye-concepts', 'banner-kuangye-quotes']
  const RED = '#b13222'
  const STYLES = ['paper', 'dark', 'clay', 'bookmark', 'seal', 'sun', 'rubbing']
  const NO_START = '，。、；：？！」』）”’》〉…—·,.;:?!)'
  const NO_END = '「『（“‘《〈('
  const root = (document.currentScript && document.currentScript.src.replace(/[^/]*$/, '')) || 'assets/'
  const images = {}, layers = {}

  const rng = seed => { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296) }
  function hash(text) { let h = 2166136261; for (const ch of text) h = Math.imul(h ^ ch.codePointAt(0), 16777619); return h >>> 0 }
  function loadImage(name) {
    return images[name] || (images[name] = new Promise(resolve => {
      const img = new Image()
      img.onload = () => resolve(img); img.onerror = () => resolve(null)
      img.src = root + name + '.webp'
    }))
  }

  // ---------- 底纹 ----------
  function paper(ctx, W, H, c1, c2, dot, seed, density = 1) {
    const g = ctx.createRadialGradient(W * .5, H * .42, W * .1, W * .5, H * .5, Math.max(W, H) * .75)
    g.addColorStop(0, c1); g.addColorStop(1, c2)
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H)
    const r = rng(seed)
    ctx.save(); ctx.fillStyle = dot; ctx.strokeStyle = dot; ctx.lineWidth = .7
    for (let i = 0; i < W * H / 120 * density; i++) {
      ctx.globalAlpha = .018 + r() * .035
      const s = .6 + r() * 1.4
      ctx.fillRect(r() * W, r() * H, s, s)
    }
    for (let i = 0; i < 150 * density; i++) {
      ctx.globalAlpha = .025 + r() * .035
      const x = r() * W, y = r() * H, a = r() * Math.PI * 2, l = 10 + r() * 34
      ctx.beginPath(); ctx.moveTo(x, y)
      ctx.quadraticCurveTo(x + Math.cos(a) * l * .5 + (r() - .5) * 8, y + Math.sin(a) * l * .5 + (r() - .5) * 8, x + Math.cos(a) * l, y + Math.sin(a) * l)
      ctx.stroke()
    }
    ctx.restore()
  }
  // 版画植物抠成透明底，边缘淡出，可染成单色。
  function plantLayer(img, tint) {
    const key = img.src + (tint || '')
    if (layers[key]) return layers[key]
    const sw = Math.round(img.width * .62), sx = img.width - sw, sh = img.height
    const c = document.createElement('canvas'); c.width = sw; c.height = sh
    const x = c.getContext('2d')
    x.drawImage(img, sx, 0, sw, sh, 0, 0, sw, sh)
    const data = x.getImageData(0, 0, sw, sh), px = data.data
    let br = 0, n = 0
    for (let y = 0; y < 20; y++) for (let i = 0; i < 20; i++) { const k = (y * sw + i) * 4; br += .3 * px[k] + .59 * px[k + 1] + .11 * px[k + 2]; n++ }
    br /= n
    const t = tint && [1, 3, 5].map(i => parseInt(tint.slice(i, i + 2), 16))
    for (let k = 0; k < px.length; k += 4) {
      const l = .3 * px[k] + .59 * px[k + 1] + .11 * px[k + 2]
      if (t) { px[k] = t[0]; px[k + 1] = t[1]; px[k + 2] = t[2] }
      px[k + 3] = Math.round(Math.max(0, Math.min(1, (br - l - 10) / 70)) * 255)
    }
    x.putImageData(data, 0, 0)
    x.globalCompositeOperation = 'destination-in'
    let g = x.createLinearGradient(0, 0, 0, sh); g.addColorStop(0, '#000'); g.addColorStop(.5, '#000'); g.addColorStop(1, '#0000')
    x.fillStyle = g; x.fillRect(0, 0, sw, sh)
    g = x.createLinearGradient(0, 0, sw, 0); g.addColorStop(0, '#0000'); g.addColorStop(.35, '#000'); g.addColorStop(1, '#000')
    x.fillStyle = g; x.fillRect(0, 0, sw, sh)
    return (layers[key] = c)
  }
  async function drawPlant(ctx, W, o, tint, alpha, width) {
    if (location.protocol === 'file:') return
    const img = await loadImage(PLANTS[hash(o.tag || o.work) % PLANTS.length])
    if (!img) return
    try {
      const layer = plantLayer(img, tint)
      const pw = W * width, ph = pw * layer.height / layer.width
      ctx.save(); ctx.globalAlpha = alpha
      ctx.translate(pw - W * .04, -ph * .08); ctx.scale(-1, 1)
      ctx.drawImage(layer, 0, 0, pw, ph)
      ctx.restore()
    } catch (e) { /* 画布受限时不画植物 */ }
  }

  // ---------- 文字 ----------
  function markKey(text) {
    const parts = text.match(/[^。！？]+[。！？」”]*/g) || [text]
    const last = parts[parts.length - 1]
    const from = parts.length > 1 && last.length <= text.length * .62 ? text.length - last.length : text.length
    return Array.from(text).map((ch, i) => ({ ch, key: i >= from }))
  }
  function wrap(ctx, chars, maxW) {
    const lines = []; let line = [], w = 0
    for (const c of chars) {
      const cw = ctx.measureText(c.ch).width
      if (line.length && w + cw > maxW && !NO_START.includes(c.ch)) {
        const moved = []
        while (line.length > 1 && NO_END.includes(line[line.length - 1].ch)) moved.unshift(line.pop())
        lines.push(line); line = moved; w = moved.reduce((s, m) => s + ctx.measureText(m.ch).width, 0)
      }
      line.push(c); w += cw
    }
    if (line.length) lines.push(line)
    return lines
  }
  // 短句按分句断行：每个分句一行放得下、且不超过 3 行时，就在逗号处换行。
  function clauses(ctx, chars, maxW) {
    const out = []; let cur = []
    chars.forEach((c, i) => { cur.push(c); if ('，；：！？。'.includes(c.ch) && i < chars.length - 1 && !'」”'.includes(chars[i + 1].ch)) { out.push(cur); cur = [] } })
    if (cur.length) out.push(cur)
    if (out.length < 2 || out.length > 3) return null
    if (out.some(l => l.reduce((s, c) => s + ctx.measureText(c.ch).width, 0) > maxW)) return null
    out.clause = true
    return out
  }
  // 在 box 里横排：从 maxFs 往下试，直到放得下；末行不留孤字。
  function textBlock(ctx, chars, box, o) {
    const { maxFs = 84, minFs = 30, lh = 1.86, weight = 700, align = 'center', ink, key = ink } = o
    const font = fs => `${weight} ${fs}px BookSong`
    let fs = maxFs, lines
    for (; fs >= minFs; fs -= 2) {
      ctx.font = font(fs)
      let width = box.w
      lines = clauses(ctx, chars, width) || wrap(ctx, chars, width)
      for (let t = 0; lines.length > 1 && !lines.clause && t < 6 && lines[lines.length - 1].length < Math.min(4, lines[0].length / 2); t++) { width -= fs; lines = wrap(ctx, chars, width) }
      if (lines.length * fs * lh <= box.h) break
    }
    fs = Math.max(fs, minFs); ctx.font = font(fs)
    const h = lines.length * fs * lh, y0 = box.y + (o.top ? 0 : (box.h - h) / 2)
    ctx.textBaseline = 'middle'; ctx.textAlign = 'left'
    lines.forEach((line, i) => {
      const ws = line.map(c => ctx.measureText(c.ch).width)
      const lw = ws.reduce((a, b) => a + b, 0)
      let x = align === 'left' ? box.x : box.x + (box.w - lw) / 2
      const y = y0 + fs * lh * (i + .5)
      line.forEach((c, j) => { ctx.fillStyle = c.key ? key : ink; ctx.fillText(c.ch, x, y); x += ws[j] })
    })
    return { top: y0, bottom: y0 + h, fs }
  }
  // 竖排：右起成列；逗号句号挪到格子右上，括号引号转 90°。
  const V_SHIFT = '，。、．,.', V_ROT = '「」『』“”‘’《》〈〉（）()—…～-'
  // 竖排引号按直排习惯画成直角引号（转 90° 后即 ﹁﹂）
  const V_QUOTE = { '“': '「', '”': '」', '‘': '『', '’': '』' }
  function vColumns(n, fs, h) { const per = Math.max(1, Math.floor(h / (fs * 1.06))); return { per, cols: Math.ceil(n / per) } }
  function drawVertical(ctx, chars, x0, y0, colW, per, fs, ink, key) {
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    chars.forEach((c, i) => {
      const col = Math.floor(i / per), row = i % per
      const cx = x0 - colW * (col + .5), cy = y0 + fs * 1.06 * (row + .5)
      ctx.fillStyle = c.key ? key : ink
      if (V_ROT.includes(c.ch)) { ctx.save(); ctx.translate(cx, cy); ctx.rotate(Math.PI / 2); ctx.fillText(V_QUOTE[c.ch] || c.ch, 0, 0); ctx.restore() }
      else if (V_SHIFT.includes(c.ch)) ctx.fillText(c.ch, cx + fs * .55, cy - fs * .5)
      else ctx.fillText(c.ch, cx, cy)
    })
  }
  // 竖排时避免列首标点：标点落在列首就挤回上一列末尾（列长允许 +1）。
  function vertLayout(chars, per) {
    const cols = []; let col = []
    for (const c of chars) {
      if (col.length >= per) {
        if (NO_START.includes(c.ch)) { col.push(c); continue }
        cols.push(col); col = []
      }
      col.push(c)
    }
    if (col.length) cols.push(col)
    return cols
  }

  // ---------- 印章与落款 ----------
  function seal(ctx, x, y, s, color = RED, worn = 0, seed = 7) {
    ctx.save()
    ctx.fillStyle = color
    const r = s * .06
    ctx.beginPath()
    ctx.moveTo(x + r, y); ctx.lineTo(x + s - r, y); ctx.quadraticCurveTo(x + s, y, x + s, y + r)
    ctx.lineTo(x + s, y + s - r); ctx.quadraticCurveTo(x + s, y + s, x + s - r, y + s)
    ctx.lineTo(x + r, y + s); ctx.quadraticCurveTo(x, y + s, x, y + s - r)
    ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.fill()
    ctx.strokeStyle = 'rgba(255,248,236,.85)'; ctx.lineWidth = s * .025
    ctx.strokeRect(x + s * .08, y + s * .08, s * .84, s * .84)
    ctx.fillStyle = '#fff8ec'; ctx.font = `700 ${Math.round(s * .34)}px BookSong`
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    ctx.fillText('毛', x + s * .7, y + s * .31); ctx.fillText('选', x + s * .7, y + s * .69)
    ctx.fillText('书', x + s * .3, y + s * .31); ctx.fillText('屋', x + s * .3, y + s * .69)
    if (worn) { // 印泥不匀：随机点几处浅斑
      const rr = rng(seed); ctx.fillStyle = color
      for (let i = 0; i < worn; i++) { ctx.globalAlpha = .25 + rr() * .5; ctx.beginPath(); ctx.arc(x + s * (.1 + rr() * .8), y + s * (.1 + rr() * .8), s * (.008 + rr() * .02), 0, 7); ctx.fill() }
    }
    ctx.restore()
  }
  function footer(ctx, W, H, s, urlColor, sealColor) {
    const sx = W - 96 - s, sy = H - 96 - s
    seal(ctx, sx, sy, s, sealColor)
    ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic'; ctx.fillStyle = urlColor
    ctx.font = '400 24px BookSong'; ctx.fillText('毛选书屋 · 卷一', sx - 26, sy + s - 40)
    ctx.font = '22px Georgia, serif'; ctx.fillText(URL_TEXT, sx - 26, sy + s - 6)
  }
  function source(ctx, o, W, y, color, rule) {
    if (rule) { ctx.strokeStyle = rule; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(W / 2 - 90, y); ctx.lineTo(W / 2 + 90, y); ctx.stroke() }
    ctx.fillStyle = color; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    ctx.font = '400 30px BookSong'; ctx.fillText(`《${o.work}》第 ${o.para} 段`, W / 2, y + 48)
  }

  // ---------- 七种样式 ----------
  const draw = {
    async paper(ctx, W, H, o, tone) {
      const th = tone === 'clay'
        ? { c1: '#bb402a', c2: '#92281d', dot: '#fcd2ac', ink: '#fff8eb', key: '#ffda93', grey: '#ffead5', rule: '#e5a67e', url: '#ffdfbe', plant: '#ffcb89', a: .24 }
        : tone === 'dark'
        ? { c1: '#152d32', c2: '#10252a', dot: '#e9dfc6', ink: '#f2efe8', key: '#e8b878', grey: '#c9d2ce', rule: 'rgba(232,184,120,.55)', url: '#9fb1ac', plant: '#e6c98e', a: .3 }
        : { c1: '#f6f0e2', c2: '#efe6d2', dot: '#5a4a2a', ink: '#1f2a2a', key: '#ad3122', grey: '#6d6a60', rule: '#c9bfa8', url: '#8a8476', plant: null, a: .2 }
      paper(ctx, W, H, th.c1, th.c2, th.dot, hash(o.text), o.density)
      await drawPlant(ctx, W, o, th.plant, th.a, o.square ? .62 : .72)
      const box = o.square ? { x: 120, y: 250, w: 840, h: 470 } : { x: 120, y: 330, w: 840, h: 690 }
      const t = textBlock(ctx, markKey(o.text), box, { ink: th.ink, key: th.key })
      ctx.fillStyle = th.key; ctx.fillRect(W / 2 - 22, t.top - t.fs * .9, 44, 3)
      source(ctx, o, W, t.bottom + t.fs * .55 + 40, th.grey, th.rule)
      footer(ctx, W, H, 92, th.url)
    },
    dark(ctx, W, H, o) { return draw.paper(ctx, W, H, o, 'dark') },
    clay(ctx, W, H, o) { return draw.paper(ctx, W, H, o, 'clay') },

    bookmark(ctx, W, H, o) {
      paper(ctx, W, H, '#ece4d3', '#ddd2bb', '#4a3a20', hash(o.text) + 1, o.density)
      const bw = o.square ? 340 : 380, top = o.square ? 190 : 230, bh = H - top - (o.square ? 70 : 110)
      const bx = (W - bw) / 2
      ctx.save(); ctx.shadowColor = 'rgba(60,40,10,.22)'; ctx.shadowBlur = 28; ctx.shadowOffsetY = 10
      ctx.fillStyle = '#fbf6ea'; ctx.fillRect(bx, top, bw, bh); ctx.restore()
      ctx.save(); ctx.beginPath(); ctx.rect(bx, top, bw, bh); ctx.clip()
      const g = ctx.createLinearGradient(bx, top, bx + bw, top + bh); g.addColorStop(0, '#fdf9ef'); g.addColorStop(1, '#f3ead6')
      ctx.fillStyle = g; ctx.fillRect(bx, top, bw, bh)
      const r = rng(hash(o.text) + 3); ctx.fillStyle = '#5a4a2a'
      for (let i = 0; i < bw * bh / 150 * (o.density || 1); i++) { ctx.globalAlpha = .02 + r() * .04; ctx.fillRect(bx + r() * bw, top + r() * bh, 1.2, 1.2) }
      ctx.restore()
      ctx.strokeStyle = 'rgba(173,49,34,.55)'; ctx.lineWidth = 1.2; ctx.strokeRect(bx + 16, top + 16, bw - 32, bh - 32)
      ctx.strokeStyle = 'rgba(173,49,34,.25)'; ctx.lineWidth = 1; ctx.strokeRect(bx + 22, top + 22, bw - 44, bh - 44)
      // 穗：孔眼 → 绳 → 结 → 散开的穗丝
      const cx = W / 2, hy = top + 44
      ctx.fillStyle = '#d9ceb6'; ctx.beginPath(); ctx.arc(cx, hy, 9, 0, 7); ctx.fill()
      ctx.strokeStyle = RED; ctx.lineWidth = 3; ctx.lineCap = 'round'
      ctx.beginPath(); ctx.moveTo(cx, hy); ctx.bezierCurveTo(cx - 16, hy - 50, cx + 18, top - 40, cx + 4, top - 70); ctx.stroke()
      ctx.fillStyle = RED; ctx.beginPath(); ctx.ellipse(cx + 4, top - 78, 9, 12, 0, 0, 7); ctx.fill()
      const rr = rng(11)
      for (let i = 0; i < 22; i++) {
        const a = -Math.PI / 2 + (i / 21 - .5) * .7, l = (o.square ? 58 : 92) + rr() * 16
        ctx.globalAlpha = .55 + rr() * .45; ctx.lineWidth = 1.3
        ctx.beginPath(); ctx.moveTo(cx + 4, top - 86)
        ctx.quadraticCurveTo(cx + 4 + Math.cos(a) * l * .5 + 6, top - 86 + Math.sin(a) * l * .5, cx + 4 + Math.cos(a) * l, top - 86 + Math.sin(a) * l); ctx.stroke()
      }
      ctx.globalAlpha = 1
      // 正文竖排 + 左侧落款小字一列
      const chars = markKey(o.text)
      const sealS = o.square ? 46 : 56
      const area = { x: bx + 40, y: top + 88, w: bw - 80, h: bh - 88 - sealS - 60 }
      const srcW = 34, availW = area.w - srcW - 14
      let fs = 64, per, cols
      for (; fs >= 24; fs -= 2) {
        per = Math.floor(area.h / (fs * 1.06))
        cols = vertLayout(chars, per)
        if (cols.length * fs * 1.5 <= availW && Math.max(...cols.map(c => c.length)) * fs * 1.06 <= area.h) break
      }
      // 列长取平均，短句不全挤在第一列；平均后列数变多就保留原排法
      const even = vertLayout(chars, Math.max(Math.ceil(chars.length / cols.length), 1))
      if (even.length <= cols.length) cols = even
      const colW = fs * 1.5, blockW = cols.length * colW
      const x0 = area.x + srcW + 14 + (availW + blockW) / 2
      ctx.font = `700 ${fs}px BookSong`
      const longest = Math.max(...cols.map(c => c.length))
      const y0 = area.y + Math.max(0, (area.h - longest * fs * 1.06) / 2.6)
      cols.forEach((col, i) => drawVertical(ctx, col, x0 - colW * i, y0, colW, col.length + 1, fs, '#1f2a2a', '#ad3122'))
      ctx.font = '400 22px BookSong'
      const src = Array.from(`《${o.work}》第${o.para}段`).map(ch => ({ ch }))
      const srcTop = area.y + area.h - src.length * 22 * 1.06
      drawVertical(ctx, src, area.x + srcW, Math.max(area.y, srcTop), srcW, src.length + 1, 22, '#7a7266', '#7a7266')
      seal(ctx, cx - sealS / 2, top + bh - sealS - 40, sealS)
      ctx.fillStyle = '#8a8270'; ctx.font = '20px Georgia, serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic'
      ctx.fillText(URL_TEXT, cx, Math.min(H - 28, top + bh + 44))
    },

    seal(ctx, W, H, o) {
      paper(ctx, W, H, '#fcfaf4', '#f5f0e4', '#6a5a3a', hash(o.text) + 2, (o.density || 1) * .6)
      ctx.strokeStyle = '#bdb092'; ctx.lineWidth = 1.2; ctx.strokeRect(56, 56, W - 112, H - 112)
      ctx.strokeStyle = '#d8ceb8'; ctx.lineWidth = .8; ctx.strokeRect(66, 66, W - 132, H - 132)
      const s = o.square ? 170 : 220, sx = W - 150 - s, sy = H - 150 - s
      const box = o.square ? { x: 150, y: 190, w: 780, h: 470 } : { x: 150, y: 250, w: 780, h: 720 }
      const t = textBlock(ctx, markKey(o.text), box, { maxFs: 66, minFs: 28, lh: 1.95, align: 'left', ink: '#1f2a2a', key: '#ad3122', top: false })
      ctx.fillStyle = '#ad3122'; ctx.fillRect(150, t.top - 34, 30, 3)
      ctx.save(); ctx.translate(sx + s / 2, sy + s / 2); ctx.rotate(-.03); seal(ctx, -s / 2, -s / 2, s, RED, 60, hash(o.text)); ctx.restore()
      ctx.fillStyle = '#6d6a60'; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic'
      ctx.font = '400 28px BookSong'; ctx.fillText(`——《${o.work}》第 ${o.para} 段`, 150, sy + s - 46)
      ctx.fillStyle = '#9a9384'; ctx.font = '21px Georgia, serif'; ctx.fillText(URL_TEXT, 150, sy + s - 8)
    },

    sun(ctx, W, H, o) {
      paper(ctx, W, H, '#f7f1e3', '#ece2cc', '#5a4a2a', hash(o.text) + 4, o.density)
      const sq = o.square, sr = sq ? 84 : 112, scx = W * .72, scy = sq ? 196 : 262
      ctx.save()
      const sg = ctx.createRadialGradient(scx, scy, sr * .2, scx, scy, sr * 1.35)
      sg.addColorStop(0, 'rgba(196,58,38,.95)'); sg.addColorStop(.7, 'rgba(186,52,34,.9)'); sg.addColorStop(.74, 'rgba(186,52,34,.35)'); sg.addColorStop(1, 'rgba(186,52,34,0)')
      ctx.fillStyle = sg; ctx.beginPath(); ctx.arc(scx, scy, sr * 1.35, 0, 7); ctx.fill()
      const sr2 = rng(hash(o.work) + 2) // 洇开的边：几层略偏的淡圆 + 干笔丝
      for (let i = 0; i < 7; i++) { ctx.globalAlpha = .1; ctx.fillStyle = '#c0391f'; ctx.beginPath(); ctx.arc(scx + (sr2() - .5) * sr * .12, scy + (sr2() - .5) * sr * .12, sr * (.96 + sr2() * .08), 0, 7); ctx.fill() }
      ctx.restore()
      // 远山三层：越远越淡，山脚化入雾
      const r = rng(hash(o.work) + 9), base = sq ? H * .78 : H * .76
      ;[[.10, 0, 60], [.16, 46, 80], [.26, 100, 70]].forEach(([a, dy, amp], k) => {
        const y = base + dy, ph = r() * 6, f1 = 2 + r() * 2, f2 = 5 + r() * 3
        ctx.beginPath(); ctx.moveTo(0, H)
        for (let x = 0; x <= W; x += 12) {
          const v = Math.sin(x / W * Math.PI * f1 + ph) * .6 + Math.sin(x / W * Math.PI * f2 + ph * 2) * .25 + Math.sin(x / W * Math.PI * 13 + k) * .06
          ctx.lineTo(x, y - (v + 1) * amp * .5 - (k === 0 ? amp * .5 : 0))
        }
        ctx.lineTo(W, H); ctx.closePath()
        const hg = ctx.createLinearGradient(0, y - amp, 0, H)
        hg.addColorStop(0, `rgba(21,45,50,${a})`); hg.addColorStop(.55, `rgba(21,45,50,${a * .55})`); hg.addColorStop(1, `rgba(21,45,50,${a * .15})`)
        ctx.fillStyle = hg; ctx.fill()
      })
      const mist = ctx.createLinearGradient(0, H - 160, 0, H); mist.addColorStop(0, 'rgba(247,241,227,0)'); mist.addColorStop(1, 'rgba(247,241,227,.85)')
      ctx.fillStyle = mist; ctx.fillRect(0, H - 160, W, 160)
      const by = scy + sr + (sq ? 34 : 44), box = { x: 120, y: by, w: 840, h: base - (sq ? 140 : 160) - by }
      const t = textBlock(ctx, markKey(o.text), box, { maxFs: 76, ink: '#1c2a2b', key: '#ad3122' })
      source(ctx, o, W, t.bottom + t.fs * .4 + 24, '#5f5b52', '#b9ab8c')
      footer(ctx, W, H, 88, '#5f6a66')
    },

    rubbing(ctx, W, H, o) {
      const g = ctx.createRadialGradient(W * .5, H * .45, W * .1, W * .5, H * .5, Math.max(W, H) * .8)
      g.addColorStop(0, '#1d1d1c'); g.addColorStop(1, '#0c0c0c')
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H)
      const r = rng(hash(o.text) + 5), d = o.density || 1
      for (let i = 0; i < 40; i++) { // 墨色深浅不匀
        const x = r() * W, y = r() * H, rad = 60 + r() * 220
        const bg = ctx.createRadialGradient(x, y, 0, x, y, rad)
        bg.addColorStop(0, `rgba(70,68,64,${.05 + r() * .07})`); bg.addColorStop(1, 'rgba(70,68,64,0)')
        ctx.fillStyle = bg; ctx.fillRect(x - rad, y - rad, rad * 2, rad * 2)
      }
      ctx.fillStyle = '#d8d2c4'
      for (let i = 0; i < W * H / 90 * d; i++) { ctx.globalAlpha = .02 + r() * .07; const s = .6 + r() * 1.8; ctx.fillRect(r() * W, r() * H, s, s) }
      ctx.globalAlpha = 1
      ctx.strokeStyle = 'rgba(216,210,196,.32)'; ctx.lineWidth = 2; ctx.strokeRect(64, 64, W - 128, H - 128)
      ctx.strokeStyle = 'rgba(216,210,196,.18)'; ctx.lineWidth = 1; ctx.strokeRect(76, 76, W - 152, H - 152)
      // 字先画在单独一层，再随机啃掉细点，像拓片里石面的斑驳
      const layer = document.createElement('canvas'); layer.width = ctx.canvas.width; layer.height = ctx.canvas.height
      const lx = layer.getContext('2d'); lx.setTransform(ctx.getTransform())
      const box = o.square ? { x: 130, y: 230, w: 820, h: 480 } : { x: 130, y: 320, w: 820, h: 700 }
      const t = textBlock(lx, markKey(o.text), box, { ink: '#ece7dc', key: '#ece7dc' })
      lx.textAlign = 'center'; lx.fillStyle = '#bdb6a8'; lx.font = '400 30px BookSong'; lx.textBaseline = 'middle'
      lx.fillText(`《${o.work}》第 ${o.para} 段`, W / 2, t.bottom + t.fs * .55 + 88)
      lx.globalCompositeOperation = 'destination-out'
      const rr = rng(hash(o.text) + 8)
      for (let i = 0; i < 5200 * d; i++) { // 圆斑大小不一，偶有一道细裂纹
        lx.globalAlpha = .25 + rr() * .75
        const x = box.x - 20 + rr() * (box.w + 40), y = box.y - 40 + rr() * (box.h + 220)
        if (rr() < .04) { lx.lineWidth = .8 + rr(); lx.beginPath(); lx.moveTo(x, y); lx.quadraticCurveTo(x + (rr() - .5) * 20, y + (rr() - .5) * 20, x + (rr() - .5) * 46, y + (rr() - .5) * 46); lx.stroke(); continue }
        lx.beginPath(); lx.ellipse(x, y, .5 + rr() * rr() * 3.2, .5 + rr() * rr() * 3.2, rr() * 3, 0, 7); lx.fill()
      }
      ctx.drawImage(layer, 0, 0, layer.width, layer.height, 0, 0, W, H)
      ctx.strokeStyle = 'rgba(216,210,196,.4)'; ctx.lineWidth = 1
      ctx.beginPath(); ctx.moveTo(W / 2 - 90, t.bottom + t.fs * .55 + 40); ctx.lineTo(W / 2 + 90, t.bottom + t.fs * .55 + 40); ctx.stroke()
      footer(ctx, W, H, 88, '#8f897d', '#a8342a')
    }
  }

  async function render(opts) {
    const o = { ...opts }
    o.square = o.shape === 'square'
    const W = 1080, H = o.square ? 1080 : 1440, S = o.scale || 2
    o.density = Math.min(1, S * 1.2)
    const sample = o.text + o.work + '毛选书屋第段《》卷一'
    await Promise.all([document.fonts.load('700 80px BookSong', sample), document.fonts.load('400 30px BookSong', sample)])
    const c = document.createElement('canvas')
    c.width = Math.round(W * S); c.height = Math.round(H * S)
    const ctx = c.getContext('2d'); ctx.scale(S, S)
    await (draw[o.style] || draw.paper)(ctx, W, H, o)
    return c
  }
  const toBlob = c => new Promise(res => c.toBlob(res, 'image/png'))

  // ---------- 页面：缩略图切换、尺寸、复制 / 分享 ----------
  function mount() {
    const studio = document.getElementById('qstudio')
    if (!studio) return
    const fig = document.getElementById('qcard-prev'), bar = document.getElementById('qstyle-bar')
    const status = document.getElementById('copy-status'), save = document.getElementById('qcard-save')
    const sizeBtns = [...studio.querySelectorAll('[data-shape]')], styleBtns = [...bar.querySelectorAll('[data-style]')]
    const phone = matchMedia('(pointer:coarse)').matches || /Android|iPhone|iPad/i.test(navigator.userAgent)
    const view = document.createElement('canvas'); view.className = 'qcard-canvas'; view.setAttribute('aria-hidden', 'true')
    fig.prepend(view); fig.classList.add('has-canvas')
    let cur = null, style = 'paper', shape = 'portrait', ticket = 0, thumbsFor = ''
    try { style = STYLES.includes(localStorage.getItem('zxl.card.style')) ? localStorage.getItem('zxl.card.style') : 'paper' } catch (e) {}
    if (phone) {
      save.title = '分享图片'; save.setAttribute('aria-label', '分享图片')
      save.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V4m-4 4 4-4 4 4M6 12v7h12v-7"/></svg>'
    }
    const opts = extra => ({ text: cur.t, work: cur.w, para: cur.p, tag: (document.querySelector('.qt.selected') || {}).dataset?.tag || '', style, shape, ...extra })
    function say(text) { status.textContent = text; clearTimeout(say.t); say.t = setTimeout(() => (status.textContent = ''), 2600) }
    async function paint() {
      if (!cur) return
      const my = ++ticket
      styleBtns.forEach(b => b.setAttribute('aria-checked', String(b.dataset.style === style)))
      sizeBtns.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.shape === shape)))
      const c = await render(opts({ scale: 1 }))
      if (my !== ticket) return
      view.width = c.width; view.height = c.height; view.getContext('2d').drawImage(c, 0, 0)
      const key = cur.t + shape
      if (thumbsFor !== key) {
        thumbsFor = key
        for (const b of styleBtns) {
          const t = await render(opts({ style: b.dataset.style, scale: .1 }))
          if (my !== ticket) return
          const tc = b.querySelector('canvas'); tc.width = t.width; tc.height = t.height; tc.getContext('2d').drawImage(t, 0, 0)
        }
      }
    }
    document.addEventListener('qcard:change', e => { cur = e.detail; paint() })
    styleBtns.forEach(b => b.addEventListener('click', () => { style = b.dataset.style; try { localStorage.setItem('zxl.card.style', style) } catch (e) {} paint() }))
    bar.addEventListener('keydown', e => {
      const i = STYLES.indexOf(style), d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]
      if (!d) return
      e.preventDefault(); style = STYLES[(i + d + STYLES.length) % STYLES.length]; paint()
      styleBtns.find(b => b.dataset.style === style).focus()
    })
    sizeBtns.forEach(b => b.addEventListener('click', () => { shape = b.dataset.shape; paint() }))

    let dlg
    function showImage(url, hint) {
      if (!dlg) {
        dlg = document.createElement('dialog'); dlg.className = 'qcard-dialog'
        dlg.innerHTML = '<form method="dialog"><button aria-label="关闭">×</button></form><img alt=""><p></p>'
        dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close() })
        document.body.append(dlg)
      }
      dlg.querySelector('img').src = url; dlg.querySelector('img').alt = cur.t
      dlg.querySelector('p').textContent = hint
      dlg.showModal()
    }
    save.addEventListener('click', async () => {
      if (!cur) return
      save.disabled = true
      try {
        const canvas = await render(opts({ scale: 2 }))
        const name = `毛选书屋-${cur.w}-p${cur.p}${shape === 'square' ? '-1x1' : ''}.png`
        if (phone) {
          const blob = await toBlob(canvas), file = new File([blob], name, { type: 'image/png' })
          if (navigator.canShare && navigator.canShare({ files: [file] })) {
            try { await navigator.share({ files: [file], title: '毛选书屋 · ' + cur.w }) } catch (e) { if (e.name !== 'AbortError') showImage(canvas.toDataURL('image/png'), '长按图片保存到相册') }
          } else showImage(canvas.toDataURL('image/png'), '长按图片保存到相册')
        } else {
          try {
            await navigator.clipboard.write([new ClipboardItem({ 'image/png': toBlob(canvas) })])
            say('已复制图片，可直接粘贴')
          } catch (e) { showImage(canvas.toDataURL('image/png'), '浏览器不允许直接复制，可右键图片复制或另存为') }
        }
      } finally { save.disabled = false }
    })
  }

  window.QuoteCard = { render, styles: STYLES }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount, { once: true }); else mount()
})()
