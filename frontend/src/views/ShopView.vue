<script setup>
import { computed, ref, watch } from "vue";
import { getBestProducts, getGoldbox, searchProducts } from "../api";
import ContentPanel from "../components/ContentPanel.vue";
import ProductCards from "../components/ProductCards.vue";

// page: { type: "best" | "search" | "goldbox", title, bestId?, keyword? }
const props = defineProps({ page: { type: Object, required: true } });
const emit = defineEmits(["search"]);

const products = ref([]);
const selected = ref(null);
const loading = ref(false);
const error = ref("");
const sort = ref("rank");
const rocketOnly = ref(false);
const nameFilter = ref("");
let latest = 0;

const visible = computed(() => {
  // Every typed word must appear in the name.
  const words = nameFilter.value.toLowerCase().split(/\s+/).filter(Boolean);
  const list = products.value.filter(
    (p) => (!rocketOnly.value || p.is_rocket) && words.every((word) => p.name.toLowerCase().includes(word)),
  );
  if (sort.value === "low") list.sort((a, b) => a.price - b.price);
  if (sort.value === "high") list.sort((a, b) => b.price - a.price);
  return list;
});

const NOTES = {
  best: "쿠팡 파트너스 카테고리 베스트 (최대 100개)",
  search: "검색 결과 (판매 순위가 아니에요)",
  goldbox: "골드박스 특가. 매일 오전 7시 30분에 갱신돼요",
};

async function load() {
  const { type, bestId, keyword } = props.page;
  selected.value = null;
  nameFilter.value = "";
  products.value = [];
  error.value = "";
  loading.value = true;
  const ticket = ++latest;
  try {
    const result =
      type === "best" ? await getBestProducts(bestId) : type === "search" ? await searchProducts(keyword) : await getGoldbox();
    // Ignore a slow response for a page that is no longer open.
    if (ticket === latest) products.value = result;
  } catch (e) {
    if (ticket === latest) error.value = e.message;
  } finally {
    if (ticket === latest) loading.value = false;
  }
}

watch(() => props.page, load, { immediate: true });
</script>

<template>
  <div class="page" :class="{ split: selected }">
    <section class="page-main">
      <div class="shop">
        <h1>{{ page.title }}</h1>
        <p class="muted">{{ NOTES[page.type] }}</p>
        <div class="toolbar">
          <input
            v-if="page.type !== 'search'"
            v-model="nameFilter"
            type="search"
            class="name-filter"
            placeholder="이 목록에서 이름으로 찾기"
            aria-label="이 목록에서 상품 이름으로 찾기"
          />
          <span v-if="products.length" class="muted count">{{ visible.length }}개</span>
          <label><input v-model="rocketOnly" type="checkbox" /> 로켓배송만</label>
          <select v-model="sort" aria-label="정렬">
            <option value="rank">{{ page.type === "best" ? "베스트 순위순" : "기본 순서" }}</option>
            <option value="low">낮은 가격순</option>
            <option value="high">높은 가격순</option>
          </select>
        </div>
        <p v-if="loading" class="muted">불러오는 중…</p>
        <div v-else-if="error">
          <p class="error">{{ error }}</p>
          <button type="button" @click="load">다시 시도</button>
        </div>
        <div v-else-if="!visible.length">
          <p class="muted">조건에 맞는 상품이 없어요.</p>
          <button v-if="nameFilter.trim()" type="button" class="primary" @click="emit('search', nameFilter.trim())">
            쿠팡 전체에서 '{{ nameFilter.trim() }}' 검색
          </button>
        </div>
        <ProductCards v-else :products="visible" :show-rank="page.type === 'best'" writable @write="selected = $event" />
      </div>
    </section>
    <ContentPanel v-if="selected" :key="selected.product_id" :product="selected" @close="selected = null" />
  </div>
</template>
