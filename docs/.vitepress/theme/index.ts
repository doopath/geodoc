import DefaultTheme from 'vitepress/theme'
import PracticeGenerator from './practice/PracticeGenerator.vue'
import './custom.css'

export default {
  ...DefaultTheme,
  enhanceApp({ app }) {
    app.component('PracticeGenerator', PracticeGenerator)
  },
}