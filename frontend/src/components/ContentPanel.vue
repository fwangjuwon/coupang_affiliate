<script setup>
import { computed, ref } from "vue";
import { generateContent } from "../api";
import { useCopy } from "../clipboard";
import { getShortLink } from "../deeplinks";
import { buildPostHtml, copyRich } from "../richPost";

const props = defineProps({ product: { type: Object, required: true } });
defineEmits(["close"]);

const CHANNELS = [
  ["blog", "블로그"],
  ["youtube", "유튜브 쇼츠"],
  ["instagram", "인스타 릴스"],
  ["xiaohongshu", "샤오홍슈"],
];

const STYLES = [
  ["empathy", "공감형"],
  ["short", "짧고 굵게"],
  ["review", "내 후기형"],
];

const channel = ref("blog");
const style = ref("empathy");
const note = ref("");
const result = ref(null);
const resultChannel = ref("blog");
const mode = ref("preview");
const loading = ref(false);
const error = ref("");
const richState = ref("");
const { copied, copy } = useCopy();

const previewHtml = computed(() =>
  result.value
    ? buildPostHtml({
        text: result.value.content,
        imageUrl: props.product.image_url,
        link: result.value.link,
        name: props.product.name,
      })
    : "",
);

async function generate() {
  if (style.value === "review" && !note.value.trim()) {
    error.value = "후기형은 직접 써본 느낌을 메모에 적어야 만들 수 있어요.";
    return;
  }
  loading.value = true;
  error.value = "";
  result.value = null;
  const { name, price, partner_url, category, is_rocket, is_free_shipping } = props.product;
  const requested = channel.value;
  try {
    // The draft uses the short deeplink; the long partner link still earns if shortening fails.
    const link = await getShortLink(partner_url).catch(() => partner_url);
    result.value = await generateContent(
      { name, price, partner_url: link, category, is_rocket, is_free_shipping },
      requested,
      style.value,
      note.value,
    );
    resultChannel.value = requested;
    mode.value = "preview";
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
}

async function copyWithImage() {
  try {
    await copyRich(previewHtml.value, result.value.content);
    richState.value = "done";
  } catch {
    richState.value = "failed";
  }
  setTimeout(() => (richState.value = ""), 2500);
}
</script>

<template>
  <aside class="panel">
    <header>
      <h2>콘텐츠 초안</h2>
      <button type="button" @click="$emit('close')">닫기</button>
    </header>
    <div class="panel-product">
      <img v-if="product.image_url" :src="product.image_url" alt="" />
      <div>
        <b>{{ product.name }}</b>
        <p class="muted">{{ product.price.toLocaleString("ko-KR") }}원</p>
      </div>
    </div>

    <div class="chips" aria-label="플랫폼">
      <button v-for="[id, label] in CHANNELS" :key="id" type="button" :class="{ primary: channel === id }" :disabled="loading" @click="channel = id">
        {{ label }}
      </button>
    </div>

    <div class="chips" aria-label="글 스타일">
      <button v-for="[id, label] in STYLES" :key="id" type="button" :class="{ primary: style === id }" :disabled="loading" @click="style = id">
        {{ label }}
      </button>
    </div>

    <label>
      메모 {{ style === "review" ? "(필수)" : "(선택)" }}: 직접 써본 느낌, 강조할 점
      <textarea v-model="note" rows="3" maxlength="1000" placeholder="예) 출근길에 써봤는데 따뜻함이 오래갔음" />
    </label>

    <button type="button" class="primary" :disabled="loading" @click="generate">
      {{ loading ? "작성 중…" : result ? "다시 만들기" : "초안 만들기" }}
    </button>
    <p v-if="error" class="error">{{ error }}</p>

    <template v-if="result">
      <p v-if="result.click_phrases.length" class="warning">
        ⚠️ 클릭을 요청하는 문장이 있어요. 운영정책상 지워주세요: <b>{{ result.click_phrases.join(" / ") }}</b>
      </p>
      <p v-if="result.warnings.length" class="warning">
        ⚠️ 상품 정보에 없는 수치가 있어요. 상세페이지에서 확인하거나 지워주세요: <b>{{ result.warnings.join(", ") }}</b>
      </p>
      <div class="chips">
        <button type="button" :class="{ primary: mode === 'preview' }" @click="mode = 'preview'">미리보기</button>
        <button type="button" :class="{ primary: mode === 'edit' }" @click="mode = 'edit'">글 수정</button>
      </div>

      <textarea v-if="mode === 'edit'" v-model="result.content" class="draft" rows="18" aria-label="생성된 초안" />
      <!-- previewHtml is built from escaped text only. -->
      <div v-else-if="resultChannel === 'blog'" class="post" v-html="previewHtml"></div>
      <div v-else class="post">
        <img v-if="product.image_url" :src="product.image_url" :alt="product.name" />
        <p class="caption">{{ result.content }}</p>
      </div>

      <div class="chips">
        <button v-if="resultChannel === 'blog'" type="button" class="primary" @click="copyWithImage">
          {{ richState === "done" ? "복사됨 ✓" : "이미지 포함 전체 복사" }}
        </button>
        <button type="button" @click="copy('text', result.content)">
          {{ copied === "text" ? "복사됨 ✓" : resultChannel === "blog" ? "글만 복사" : "초안 전체 복사" }}
        </button>
        <button type="button" @click="copy('link', result.link)">{{ copied === "link" ? "복사됨 ✓" : "링크 복사" }}</button>
      </div>
      <p v-if="richState === 'failed' || copied === 'failed'" class="error">복사하지 못했어요. 직접 선택해서 복사해주세요.</p>
      <p v-if="resultChannel === 'blog'" class="muted">블로그 글쓰기 화면에 Ctrl+V 하세요. 직접 찍은 사진을 함께 올리면 좋아요.</p>
      <p class="muted">참고한 문서: {{ result.references.join(", ") || "없음" }}</p>
      <p class="muted">AI 초안이에요. 올리기 전에 내용과 가격을 확인해주세요.</p>
    </template>
  </aside>
</template>
