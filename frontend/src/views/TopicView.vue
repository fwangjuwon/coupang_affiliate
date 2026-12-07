<script setup>
import { computed, onMounted, provide, ref, watch } from "vue";
import PublicShop from "../public/PublicShop.vue";
import { loadPage, movePick, page, removePick, setPickComment, status, updatePage, version } from "../publicPage";
import ShopView from "./ShopView.vue";

const topicIndex = ref(0);
const keyword = ref("");
const newKeyword = ref("");
const newTopic = ref("");
const topic = computed(() => page.value?.topics[topicIndex.value] ?? page.value?.topics[0]);
const searchPage = computed(() =>
  keyword.value ? { type: "search", keyword: keyword.value, title: keyword.value } : null,
);

// Picks made on this screen are grouped under the keyword they were found with.
provide("pickGroup", keyword);

// Immediate: the page may already be loaded (by a pick button elsewhere) when this screen opens.
watch(
  topic,
  (value) => {
    if (value && !value.keywords.includes(keyword.value)) keyword.value = value.keywords[0] ?? "";
  },
  { immediate: true },
);

// Errors are shown through `status`.
const save = (change) => updatePage(change).catch(() => {});
const setField = (field, value) => save((next) => (next[field] = value));

function addKeyword() {
  const value = newKeyword.value.trim();
  if (!value) return;
  const index = topicIndex.value;
  newKeyword.value = "";
  save((next) => next.topics[index].keywords.push(value)).then(() => (keyword.value = value));
}

function removeKeyword() {
  const index = topicIndex.value;
  const target = keyword.value;
  save((next) => (next.topics[index].keywords = next.topics[index].keywords.filter((item) => item !== target)));
}

function addTopic() {
  const name = newTopic.value.trim();
  if (!name) return;
  newTopic.value = "";
  save((next) => next.topics.push({ name, keywords: [] })).then(() => (topicIndex.value = page.value.topics.length - 1));
}

onMounted(loadPage);
</script>

<template>
  <div class="topics">
    <p v-if="!page" class="muted topic-empty">{{ status || "불러오는 중…" }}</p>
    <div v-else class="studio">
      <section class="studio-find">
        <div class="topic-bar">
          <div class="chips">
            <button v-for="(item, index) in page.topics" :key="item.name" type="button" :class="{ primary: index === topicIndex }" @click="topicIndex = index">
              {{ item.name }}
            </button>
            <form class="mini" @submit.prevent="addTopic">
              <input v-model="newTopic" maxlength="30" placeholder="새 주제 이름" aria-label="새 주제 이름" />
              <button type="submit">주제 추가</button>
            </form>
          </div>
          <div class="chips">
            <button v-for="item in topic.keywords" :key="item" type="button" :class="{ selected: item === keyword }" @click="keyword = item">
              {{ item }}
            </button>
            <form class="mini" @submit.prevent="addKeyword">
              <input v-model="newKeyword" maxlength="50" placeholder="검색어 추가" aria-label="검색어 추가" />
              <button type="submit">추가</button>
            </form>
            <button v-if="keyword" type="button" class="muted" @click="removeKeyword">'{{ keyword }}' 빼기</button>
            <small class="save-status" :class="{ failed: status && status !== '저장됨' && status !== '저장 중…' }" role="status">{{ status }}</small>
          </div>
        </div>
        <ShopView v-if="searchPage" :page="searchPage" />
        <p v-else class="muted topic-empty">검색어를 추가하면 상품이 나와요.</p>
      </section>

      <section class="studio-preview">
        <details class="topic-bar">
          <summary>공개 페이지 미리보기 · 이름 편집</summary>
          <label class="chips">페이지 이름 <input :value="page.title" maxlength="40" @change="setField('title', $event.target.value)" /></label>
          <label class="chips">소개 <input :value="page.intro" maxlength="100" @change="setField('intro', $event.target.value)" /></label>
          <label class="chips">픽 코너 이름 <input :value="page.pick_title" maxlength="30" @change="setField('pick_title', $event.target.value)" /></label>
        </details>
        <div class="public-scroll">
          <PublicShop :version="version">
            <template #pick-actions="{ pick }">
              <input
                class="pick-comment"
                :value="pick.comment"
                maxlength="100"
                placeholder="한 줄 코멘트"
                aria-label="한 줄 코멘트"
                @change="setPickComment(pick.product_id, $event.target.value).catch(() => {})"
              />
              <div class="pick-tools">
                <button type="button" @click="movePick(pick.product_id, -1)">←</button>
                <button type="button" @click="movePick(pick.product_id, 1)">→</button>
                <button type="button" @click="removePick(pick.product_id)">빼기</button>
              </div>
            </template>
          </PublicShop>
        </div>
      </section>
    </div>
  </div>
</template>
