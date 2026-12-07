<script setup lang="ts">
import { withBase } from 'vitepress'

const links = [
  { href: '/autocad/commands', label: 'AutoCAD / Civil 3D' },
  { href: '/excel/formulas', label: 'Excel' },
  { href: '/credo-dat/overview', label: 'ТИМ КРЕДО ДАТ' },
  { href: '/reference/terms', label: 'Справочник' },
  { href: '/practice/traverse', label: 'Практика' },
]
</script>

<template>
  <div class="NotFoundRu">
    <p class="code">404</p>
    <h1 class="title">Страница не найдена</h1>
    <p class="hint">Такой страницы на сайте нет. Попробуйте начать с одного из разделов:</p>
    <ul class="links">
      <li v-for="link in links" :key="link.href">
        <a :href="withBase(link.href)">{{ link.label }}</a>
      </li>
    </ul>
    <p class="hint">Или <a :href="withBase('/')">вернитесь на главную</a>.</p>
  </div>
</template>

<style scoped>
.NotFoundRu {
  padding: 64px 24px 96px;
  text-align: center;
}

.code {
  margin: 0;
  font-size: 4.5rem;
  font-weight: 700;
  line-height: 1;
  color: var(--gd-accent);
}

.title {
  margin: 0.75rem 0 0.5rem;
}

.hint {
  margin: 0.5rem 0;
  color: var(--vp-c-text-2);
}

.links {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.75rem 1.25rem;
  margin: 1rem 0;
  padding: 0;
  list-style: none;
}

.links a {
  color: var(--gd-accent);
  font-weight: 600;
}
</style>