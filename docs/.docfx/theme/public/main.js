export default {
  configureHljs(hljs) {
    // DocFX renders diagrams separately. Keep both fences readable on GitHub.
    hljs.registerAliases(['mermaid', 'gitignore'], { languageName: 'plaintext' })
  },
  start() {
    const search = document.getElementById('search-query')
    search?.setAttribute('aria-label', '搜尋手冊')
    // Some browsers move focus to the page before an Escape reaches the site.
    document.addEventListener('keydown', event => {
      if (event.key !== 'Escape' || event.defaultPrevented || event.isComposing || !search?.value) return
      if (event.target !== search && event.target !== document.body) return
      search.value = ''
      search.dispatchEvent(new Event('input', { bubbles: true }))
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
