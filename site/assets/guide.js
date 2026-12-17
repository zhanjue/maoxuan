(() => {
  const guide = document.querySelector('.read-guide')
  if (!guide) return

  const chapters = [...guide.querySelectorAll('.chapter-index a')]
  const sections = chapters.map(a => document.getElementById(a.hash.slice(1)))
  const root = document.documentElement
  let current = -1, queued = false

  function highlight() {
    queued = false
    const offset = (parseFloat(getComputedStyle(root).scrollPaddingTop) || 0) + 52
    let index = 0
    sections.forEach((section, i) => {
      if (section.getBoundingClientRect().top <= offset) index = i
    })
    if (window.scrollY + window.innerHeight >= root.scrollHeight - 2) index = sections.length - 1
    if (current === index) return
    chapters[current]?.removeAttribute('aria-current')
    chapters[index].setAttribute('aria-current', 'location')
    current = index
  }
  function schedule() {
    if (!queued) requestAnimationFrame(highlight)
    queued = true
  }
  window.addEventListener('scroll', schedule, { passive: true })
  const header = document.querySelector('.topbar')
  function positionIndex() {
    const sticky = ['fixed', 'sticky'].includes(getComputedStyle(header).position)
    root.style.setProperty('--guide-top', (sticky ? header.offsetHeight : 0) + 'px')
    schedule()
  }
  positionIndex()
  window.addEventListener('resize', positionIndex)
  window.addEventListener('pageshow', schedule)
  guide.addEventListener('toggle', schedule, true)

  const ring = guide.querySelector('#sj-row')
  const tabs = [...ring.querySelectorAll('[data-sj]')]
  const arcs = [...ring.querySelectorAll('svg g')]
  const panels = [...guide.querySelectorAll('#sj-panel article')]
  const previous = guide.querySelector('#sj-prev')
  const next = guide.querySelector('#sj-next')
  const count = tabs.length
  let active = 0

  function select(index, focus = false) {
    active = (index + count) % count
    tabs.forEach((tab, i) => {
      const selected = active === i
      tab.tabIndex = selected ? 0 : -1
      tab.setAttribute('aria-selected', String(selected))
      panels[i].hidden = !selected
      arcs[i].classList.toggle('active', selected)
    })
    next.textContent = active === count - 1 ? '回到感性印象 ↻' : '下一步 · ' + panels[active + 1].querySelector('h3 span').textContent + ' →'
    if (focus) tabs[active].focus({ preventScroll: true })
    schedule()
  }

  ring.setAttribute('role', 'tablist')
  ring.setAttribute('aria-label', '《实践论》四阶段')
  tabs.forEach((tab, i) => {
    tab.setAttribute('role', 'tab')
    tab.setAttribute('aria-controls', panels[i].id)
    panels[i].setAttribute('role', 'tabpanel')
    panels[i].setAttribute('aria-labelledby', tab.id)
    tab.addEventListener('click', () => select(i))
    tab.addEventListener('keydown', e => {
      const targets = { ArrowUp: i - 1, ArrowLeft: i - 1, ArrowRight: i + 1, ArrowDown: i + 1, Home: 0, End: count - 1 }
      if (!(e.key in targets) || e.metaKey || e.altKey || e.ctrlKey) return
      e.preventDefault()
      select(targets[e.key], true)
    })
  })
  previous.addEventListener('click', () => select(active - 1))
  next.addEventListener('click', () => select(active + 1))
  ring.hidden = false
  guide.querySelector('.ring-controls').hidden = false
  select(0)
  guide.querySelector('#sj-panel').setAttribute('aria-live', 'polite')
})()
