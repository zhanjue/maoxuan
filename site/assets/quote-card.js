/* 摘金句分享卡：宣纸纹底 + 单色植物 + 标题宋体居中排金句 + 出处 + 朱红小方印。
   逻辑尺寸 1080×1440（竖版）或 1080×1080（方图），按 2 倍像素比输出。
   字体只用站内 BookSong（heading/serif 子集），绘制前等字体加载完。 */
(() => {
  const PLANTS = ['banner-kuangye-pyramid', 'banner-kuangye-works', 'banner-kuangye-concepts', 'banner-kuangye-quotes']
  const URL_TEXT = 'maoxuan1.pages.dev'
  const THEMES = {
    paper: { bg: '#f6f0e2', bg2: '#efe6d2', ink: '#1f2a2a', grey: '#6d6a60', key: '#ad3122', rule: '#c9bfa8', url: '#8a8476', plant: null, plantAlpha: .2, dot: '#5a4a2a' },
    dark: { bg: '#152d32', bg2: '#10252a', ink: '#f2efe8', grey: '#c9d2ce', key: '#e8b878', rule: 'rgba(232,184,120,.55)', url: '#9fb1ac', plant: '#e6c98e', plantAlpha: .3, dot: '#e9dfc6' }
  }
  const NO_START = '，。、；：？！」』）”’》〉…—·,.;:?!)'
  const NO_END = '「『（“‘《〈('
  const root = (document.currentScript && document.currentScript.src.replace(/[^/]*$/, '')) || 'assets/'
  const cache = {}

  function rng(seed) {
    let s = seed >>> 0 || 1
    return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296)
  }
  function hash(text) {
    let h = 2166136261
    for (const ch of text) h = Math.imul(h ^ ch.codePointAt(0), 16777619)
    return h >>> 0
  }
  function loadImage(name) {
    if (!cache[name]) {
      cache[name] = new Promise((resolve) => {
        const img = new Image()
        img.onload = () => resolve(img)
        img.onerror = () => resolve(null)
        img.src = root + name + '.webp'
      })
    }
    return cache[name]
  }

  // 把版画里的植物抠成透明底：越比纸色深越不透明，色块底随之消失，没有硬边。
  function plantLayer(img, tint) {
    const sw = Math.round(img.width * .62), sx = img.width - sw, sh = img.height
    const c = document.createElement('canvas')
    c.width = sw; c.height = sh
    const x = c.getContext('2d')
    x.drawImage(img, sx, 0, sw, sh, 0, 0, sw, sh)
    const data = x.getImageData(0, 0, sw, sh), px = data.data
    // 取左上角一块当纸色
    let br = 0, n = 0
    for (let y = 0; y < 20; y++) for (let i = 0; i < 20; i++) {
      const k = (y * sw + i) * 4
      br += .3 * px[k] + .59 * px[k + 1] + .11 * px[k + 2]; n++
    }
    br /= n
    const t = tint && [parseInt(tint.slice(1, 3), 16), parseInt(tint.slice(3, 5), 16), parseInt(tint.slice(5, 7), 16)]
    for (let k = 0; k < px.length; k += 4) {
      const l = .3 * px[k] + .59 * px[k + 1] + .11 * px[k + 2]
      const a = Math.max(0, Math.min(1, (br - l - 10) / 70))
      if (t) { px[k] = t[0]; px[k + 1] = t[1]; px[k + 2] = t[2] }
      px[k + 3] = Math.round(a * 255)
    }
    x.putImageData(data, 0, 0)
    // 向下、向画面内侧（裁片左侧，镜像后为右侧）淡出，不留裁切硬边
    x.globalCompositeOperation = 'destination-in'
    let g = x.createLinearGradient(0, 0, 0, sh)
    g.addColorStop(0, '#000'); g.addColorStop(.5, '#000'); g.addColorStop(1, 'rgba(0,0,0,0)')
    x.fillStyle = g; x.fillRect(0, 0, sw, sh)
    g = x.createLinearGradient(0, 0, sw, 0)
    g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(.35, '#000'); g.addColorStop(1, '#000')
    x.fillStyle = g; x.fillRect(0, 0, sw, sh)
    return c
  }

  function paper(ctx, W, H, th, seed) {
    const g = ctx.createRadialGradient(W * .5, H * .42, W * .1, W * .5, H * .5, Math.max(W, H) * .75)
    g.addColorStop(0, th.bg); g.addColorStop(1, th.bg2)
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H)
    const r = rng(seed)
    ctx.save()
    ctx.fillStyle = th.dot
    for (let i = 0; i < W * H / 120; i++) {
      ctx.globalAlpha = .018 + r() * .035
      const s = .6 + r() * 1.4
      ctx.fillRect(r() * W, r() * H, s, s)
    }
    ctx.strokeStyle = th.dot; ctx.lineWidth = .7
    for (let i = 0; i < 150; i++) {
      ctx.globalAlpha = .025 + r() * .035
      const x = r() * W, y = r() * H, a = r() * Math.PI * 2, l = 10 + r() * 34
      ctx.beginPath(); ctx.moveTo(x, y)
      ctx.quadraticCurveTo(x + Math.cos(a) * l * .5 + (r() - .5) * 8, y + Math.sin(a) * l * .5 + (r() - .5) * 8, x + Math.cos(a) * l, y + Math.sin(a) * l)
      ctx.stroke()
    }
    ctx.restore()
  }

  // 逐字折行：避头尾标点，末行不留一两个字的孤字。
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
  function layout(ctx, chars, font, maxW, maxH, lh) {
    for (let fs = 84; fs >= 34; fs -= 2) {
      ctx.font = font(fs)
      let width = maxW, lines = wrap(ctx, chars, width)
      for (let t = 0; t < 6 && lines.length > 1 && lines[lines.length - 1].length < Math.min(4, lines[0].length / 2); t++) {
        width -= fs; lines = wrap(ctx, chars, width)
      }
      if (lines.length * fs * lh <= maxH) return { fs, lines }
    }
    ctx.font = font(34)
    return { fs: 34, lines: wrap(ctx, chars, maxW) }
  }
  // 两句以上时，最后一句作为关键句着朱红。
  function markKey(text) {
    const parts = text.match(/[^。！？]+[。！？」”]*/g) || [text]
    const chars = []
    const keyFrom = parts.length > 1 && parts[parts.length - 1].length <= text.length * .62 ? text.length - parts[parts.length - 1].length : text.length
    Array.from(text).forEach((ch, i) => chars.push({ ch, key: i >= keyFrom }))
    return chars
  }

  function seal(ctx, x, y, s) {
    ctx.save()
    ctx.fillStyle = '#b13222'
    ctx.beginPath()
    const r = s * .06
    ctx.moveTo(x + r, y); ctx.lineTo(x + s - r, y); ctx.quadraticCurveTo(x + s, y, x + s, y + r)
    ctx.lineTo(x + s, y + s - r); ctx.quadraticCurveTo(x + s, y + s, x + s - r, y + s)
    ctx.lineTo(x + r, y + s); ctx.quadraticCurveTo(x, y + s, x, y + s - r)
    ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y)
    ctx.fill()
    ctx.strokeStyle = 'rgba(255,248,236,.85)'; ctx.lineWidth = s * .025
    ctx.strokeRect(x + s * .08, y + s * .08, s * .84, s * .84)
    ctx.fillStyle = '#fff8ec'
    ctx.font = `700 ${Math.round(s * .34)}px BookSong`
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    // 印文右起竖读：毛选 / 书屋
    ctx.fillText('毛', x + s * .7, y + s * .31); ctx.fillText('选', x + s * .7, y + s * .69)
    ctx.fillText('书', x + s * .3, y + s * .31); ctx.fillText('屋', x + s * .3, y + s * .69)
    ctx.restore()
  }

  async function render({ text, work, para, tag = '', theme = 'paper', shape = 'portrait', plant = true }) {
    const th = THEMES[theme] || THEMES.paper
    const W = 1080, H = shape === 'square' ? 1080 : 1440, S = 2
    const sample = text + work + '毛选书屋第段《》'
    await Promise.all([document.fonts.load('700 80px BookSong', sample), document.fonts.load('400 30px BookSong', sample)])
    await document.fonts.ready
    const c = document.createElement('canvas')
    c.width = W * S; c.height = H * S
    const ctx = c.getContext('2d')
    ctx.scale(S, S)
    paper(ctx, W, H, th, hash(text))

    if (plant && location.protocol !== 'file:') {
      const img = await loadImage(PLANTS[hash(tag || work) % PLANTS.length])
      if (img) {
        try {
          const layer = plantLayer(img, th.plant)
          const pw = W * (shape === 'square' ? .62 : .72), ph = pw * layer.height / layer.width
          ctx.save()
          ctx.globalAlpha = th.plantAlpha
          // 右侧植物镜像后贴在左上角
          ctx.translate(pw - W * .04, -ph * .08); ctx.scale(-1, 1)
          ctx.drawImage(layer, 0, 0, pw, ph)
          ctx.restore()
        } catch (e) { /* 本地文件打开时画布受限，不画植物 */ }
      }
    }

    const mx = 120, top = shape === 'square' ? 250 : 330, maxH = shape === 'square' ? 470 : 690
    const lh = 1.86
    const chars = markKey(text)
    const font = fs => `700 ${fs}px BookSong`
    const { fs, lines } = layout(ctx, chars, font, W - mx * 2, maxH, lh)
    const blockH = lines.length * fs * lh
    const y0 = top + (maxH - blockH) / 2
    ctx.font = font(fs); ctx.textBaseline = 'middle'; ctx.textAlign = 'left'
    // 金句上方一道朱红短线
    ctx.fillStyle = th.key
    ctx.fillRect(W / 2 - 22, y0 - fs * .9, 44, 3)
    lines.forEach((line, i) => {
      const widths = line.map(c => ctx.measureText(c.ch).width)
      const lw = widths.reduce((a, b) => a + b, 0)
      let x = (W - lw) / 2
      const y = y0 + fs * lh * (i + .5)
      line.forEach((c, j) => { ctx.fillStyle = c.key ? th.key : th.ink; ctx.fillText(c.ch, x, y); x += widths[j] })
    })

    const sy = y0 + blockH + fs * .55 + 40
    ctx.strokeStyle = th.rule; ctx.lineWidth = 1
    ctx.beginPath(); ctx.moveTo(W / 2 - 90, sy); ctx.lineTo(W / 2 + 90, sy); ctx.stroke()
    ctx.fillStyle = th.grey; ctx.textAlign = 'center'
    ctx.font = '400 30px BookSong'
    ctx.fillText(`《${work}》第 ${para} 段`, W / 2, sy + 52)

    const s = 92, sx = W - 96 - s, syl = H - 96 - s
    seal(ctx, sx, syl, s)
    ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic'; ctx.fillStyle = th.url
    ctx.font = '400 24px BookSong'
    ctx.fillText('毛选书屋 · 卷一', sx - 26, syl + s - 40)
    ctx.font = '22px Georgia, serif'
    ctx.fillText(URL_TEXT, sx - 26, syl + s - 6)
    return c
  }

  async function exportCard(opts) {
    let c = await render(opts)
    let url
    try { url = c.toDataURL('image/png') } catch (e) { c = await render({ ...opts, plant: false }); url = c.toDataURL('image/png') }
    const a = document.createElement('a')
    a.href = url
    a.download = `毛选书屋-${opts.work}-p${opts.para}${opts.shape === 'square' ? '-1x1' : ''}.png`
    document.body.append(a); a.click(); a.remove()
    return url
  }
  window.QuoteCard = { render, exportCard }
})()
