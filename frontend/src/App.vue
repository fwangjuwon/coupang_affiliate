<script setup>
import { computed, ref } from "vue";
import { CATEGORIES } from "./categories";
import CategorySidebar from "./components/CategorySidebar.vue";
import ShopView from "./views/ShopView.vue";
import TopicView from "./views/TopicView.vue";

const MENU = [
  { id: "best", icon: "🏆", label: "상품별 베스트" },
  { id: "goldbox", icon: "🎁", label: "골드박스" },
  { id: "topic", icon: "⭐", label: "내 주제" },
];

const bestPage = (category) => ({ type: "best", bestId: category.id, title: `${category.name} 베스트` });

const tab = ref("best");
const best = ref(bestPage(CATEGORIES.find((category) => category.id === 1017)));
const goldbox = { type: "goldbox", title: "골드박스" };
const search = ref(null);
const keyword = ref("");

const page = computed(() => (tab.value === "goldbox" ? goldbox : tab.value === "search" ? search.value : best.value));

function selectCategory(category) {
  best.value = bestPage(category);
  tab.value = "best";
}

function runSearch(text) {
  const value = text.trim().slice(0, 50);
  if (!value) return;
  keyword.value = value;
  search.value = { type: "search", keyword: value, title: `'${value}' 검색` };
  tab.value = "search";
}
</script>

<template>
  <header class="top">
    <div class="top-row">
      <button type="button" class="brand" @click="tab = 'best'">
        partners<b>desk</b><small>쿠팡 파트너스 전용</small>
      </button>
      <form class="search" role="search" @submit.prevent="runSearch(keyword)">
        <input v-model="keyword" maxlength="50" placeholder="홍보할 상품을 검색해보세요" aria-label="상품 검색" />
        <button type="submit" aria-label="검색">🔍</button>
      </form>
    </div>
    <nav class="menu">
      <button
        v-for="item in MENU"
        :key="item.id"
        type="button"
        :class="{ active: tab === item.id }"
        :aria-current="tab === item.id ? 'page' : undefined"
        @click="tab = item.id"
      >
        <span aria-hidden="true">{{ item.icon }}</span>{{ item.label }}
      </button>
    </nav>
  </header>
  <div class="body">
    <CategorySidebar v-if="tab === 'best'" :active-id="best.bestId" @select="selectCategory" />
    <div class="content">
      <KeepAlive>
        <TopicView v-if="tab === 'topic'" />
        <ShopView v-else :key="tab" :page="page" @search="runSearch" />
      </KeepAlive>
    </div>
  </div>
</template>
