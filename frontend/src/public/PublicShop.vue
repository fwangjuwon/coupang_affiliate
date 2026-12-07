<script setup>
import { computed, onMounted, ref, watch } from "vue";

// The whole visitor-facing page: only products the owner picked. Also used as the admin preview.
const props = defineProps({ version: { type: Number, default: 0 } });

const DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.";
const ALL = "전체";
// The static build points this at a topics.json next to index.html.
const TOPICS_URL = import.meta.env.VITE_TOPICS_URL || "/api/public/topics";

const page = ref(null);
const selected = ref(ALL);
const error = ref("");

const groups = computed(() => [...new Set((page.value?.picks ?? []).map((pick) => pick.group).filter(Boolean))]);
const visible = computed(() =>
  (page.value?.picks ?? []).filter((pick) => selected.value === ALL || pick.group === selected.value),
);

async function load() {
  const response = await fetch(TOPICS_URL).catch(() => null);
  if (!response?.ok) {
    error.value = "불러오지 못했어요. 잠시 후 다시 와주세요.";
    return;
  }
  page.value = await response.json();
  error.value = "";
  document.title = page.value.title;
  if (!groups.value.includes(selected.value)) selected.value = ALL;
}

watch(() => props.version, load);
onMounted(load);
</script>

<template>
  <div class="public">
    <template v-if="page">
      <h1>{{ page.title }}</h1>
      <p class="public-intro">{{ page.intro }}</p>
      <p class="public-notice">{{ DISCLOSURE }}</p>

      <h2>⭐ {{ page.pick_title }}</h2>
      <nav v-if="groups.length > 1" class="public-tabs">
        <button v-for="name in [ALL, ...groups]" :key="name" type="button" :class="{ on: name === selected }" @click="selected = name">
          {{ name }}
        </button>
      </nav>

      <p v-if="!page.picks.length" class="public-intro">아직 고르는 중이에요.</p>
      <div v-else class="public-grid">
        <div v-for="pick in visible" :key="pick.product_id" class="public-item">
          <!-- partner_url is this account's tracking link. -->
          <a :href="pick.partner_url" target="_blank" rel="sponsored nofollow noopener">
            <img v-if="pick.image_url" :src="pick.image_url" :alt="pick.name" loading="lazy" />
            <span class="public-name">{{ pick.name }}</span>
            <span v-if="pick.comment" class="public-comment">“{{ pick.comment }}”</span>
          </a>
          <slot name="pick-actions" :pick="pick" />
        </div>
      </div>
      <p class="public-foot">가격과 재고는 판매 페이지에서 확인해 주세요.</p>
    </template>
    <p v-else class="public-intro">{{ error || "불러오는 중…" }}</p>
  </div>
</template>

<style>
.public { width: 100%; max-width: 1000px; margin: 0 auto; padding: 20px 16px; }
.public h1 { text-align: center; font-size: 22px; margin: 4px 0; }
.public h2 { font-size: 17px; margin: 24px 0 8px; }
.public-intro { text-align: center; color: #6b7280; margin: 4px 0; }
.public-notice { background: #f3f4f6; color: #4b5563; border-radius: 8px; padding: 10px 12px; font-size: 13px; text-align: center; }
.public-tabs { display: flex; gap: 8px; overflow-x: auto; padding: 4px 0; }
.public-tabs button { white-space: nowrap; font: inherit; background: #fff; color: #212b36; border: 1px solid #e5e7eb; border-radius: 999px; padding: 6px 14px; cursor: pointer; }
.public-tabs button.on { border-color: #346aff; background: #eef3ff; color: #346aff; font-weight: 700; }
.public-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: 20px 14px; margin-top: 14px; }
.public-item { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.public-grid a { display: flex; flex-direction: column; gap: 4px; color: #212b36; text-decoration: none; overflow-wrap: anywhere; }
.public-grid img { width: 100%; aspect-ratio: 1; object-fit: contain; border-radius: 10px; background: #fff; }
.public-grid a:hover img { box-shadow: 0 4px 14px rgb(0 0 0 / 12%); }
.public-name { font-size: 13px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.public-comment { font-size: 13px; color: #4b5563; }
.public-foot { margin-top: 28px; text-align: center; font-size: 12px; color: #9ca3af; }
</style>
