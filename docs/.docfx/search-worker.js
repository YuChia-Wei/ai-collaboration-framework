// DocFX Modern 2.81 worker protocol. Substring matching works without a
// Chinese word dictionary and keeps punctuation in skill IDs and CLI flags.
let pages

self.onmessage = async ({ data }) => {
  if (data.init) {
    const response = await fetch('../index.json')
    if (!response.ok) throw new Error('無法載入文件搜尋索引')
    const index = await response.json()
    pages = Object.values(index).map(({ href, title, summary }) => ({
      href,
      title: title.split(' | ')[0],
      summary: summary || '',
      text: (summary || '').toLowerCase()
    }))
    self.postMessage({ e: 'index-ready' })
    return
  }

  const words = data.q.toLowerCase().split(/\s+/).map(s => s.replace(/^\+/, '')).filter(Boolean)
  const results = []
  for (const page of pages) {
    const heading = page.title.toLowerCase()
    if (!words.length || !words.every(w => heading.includes(w) || page.text.includes(w))) continue
    const position = page.text.indexOf(words[0])
    const start = Math.max(0, position - 42)
    results.push({
      href: page.href,
      title: page.title,
      summary: (start ? '…' : '') + page.summary.slice(start, start + 170),
      score: words.filter(w => heading.includes(w)).length + Number(heading.startsWith(words[0]))
    })
  }
  results.sort((a, b) => b.score - a.score)
  self.postMessage({ e: 'query-ready', d: results })
}
