export default {
  configureHljs(hljs) {
    // DocFX renders diagrams separately. Keep both fences readable on GitHub.
    hljs.registerAliases(['mermaid', 'gitignore'], { languageName: 'plaintext' })
  },
  start() {
    const search = document.getElementById('search-query')
    search?.setAttribute('aria-label', '搜尋手冊')
    search?.addEventListener('keydown', event => {
      if (event.key === 'Escape') {
        search.value = ''
        search.dispatchEvent(new Event('input'))
      }
    })
    document.querySelector('[data-bs-target="#navpanel"]')?.setAttribute('aria-label', '切換主選單')
    document.querySelector('[data-bs-target="#tocOffcanvas"]')?.setAttribute('aria-label', '顯示目錄')

    // Keep table semantics on the desktop and reuse column names in narrow views.
    const catalog = /\/guide\/skills\/(index\.html)?$/.test(location.pathname)
      && document.querySelector('article table')
    if (catalog) {
      catalog.classList.add('catalog')
      const labels = Array.from(catalog.tHead.rows[0].cells, cell => cell.textContent)
      for (const row of catalog.tBodies[0].rows) {
        for (const cell of row.cells) cell.dataset.label = labels[cell.cellIndex]
      }
    }
  },
  iconLinks: [{
    icon: 'github',
    href: 'https://github.com/YuChia-Wei/ai-collaboration-framework',
    title: 'GitHub'
  }]
}
