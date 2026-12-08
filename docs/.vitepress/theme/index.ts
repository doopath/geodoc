import { defineComponent, h } from 'vue'
import { useData } from 'vitepress'
// Без веб-шрифтов темы: системный стек по SPEC 7.2 (macOS-стиль, без Google Fonts).
import DefaultTheme from 'vitepress/theme-without-fonts'
import PracticeGenerator from './practice/PracticeGenerator.vue'
import GdScheme from './practice/GdScheme.vue'
import HeroBackdrop from './HeroBackdrop.vue'
import NotFoundRu from './NotFound.vue'
import './custom.css'

const Layout = defineComponent({
  name: 'GdLayout',
  setup() {
    const { page } = useData()
    return () => {
      const p = page.value
      // Прямой заход на /404.html: VitePress рендерит lean-чанк 404.md без контента
      // (SSR-оболочка 404.html намеренно пуста) — показываем русский 404 через слот
      // page-top. Для unknown URL срабатывает штатный слот not-found (isNotFound).
      const direct404 = p?.relativePath === '404.md' && !p?.isNotFound
      // home-hero-before рендерится только на layout:home — слот безопасен везде
      const slots = { 'home-hero-before': () => h(HeroBackdrop) }
      if (direct404) {
        return h(DefaultTheme.Layout, null, { ...slots, 'page-top': () => h(NotFoundRu) })
      }
      return h(DefaultTheme.Layout, null, { ...slots, 'not-found': () => h(NotFoundRu) })
    }
  },
})

export default {
  ...DefaultTheme,
  Layout,
  enhanceApp({ app }) {
    app.component('PracticeGenerator', PracticeGenerator)
    app.component('GdScheme', GdScheme)
  },
}
