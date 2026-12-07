<script setup>
import { reactive } from "vue";
import { useCopy } from "../clipboard";
import { getShortLink, shortLinks } from "../deeplinks";
import PickButton from "./PickButton.vue";

defineProps({
  products: { type: Array, required: true },
  writable: { type: Boolean, default: false },
  showRank: { type: Boolean, default: true },
});
defineEmits(["write"]);

const DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.";
const busy = reactive({});
const errors = reactive({});
const { copied, copy } = useCopy();

const withDisclosure = (product, link) => `${DISCLOSURE}\n\n${product.name}\n${link}`;

// One click: create the short link, then copy it together with the disclosure notice.
async function makeLink(product) {
  const key = product.partner_url;
  busy[key] = true;
  errors[key] = "";
  try {
    const link = await getShortLink(key);
    await copy(key, withDisclosure(product, link));
  } catch (error) {
    errors[key] = error.message;
  } finally {
    busy[key] = false;
  }
}
</script>

<template>
  <div class="cards">
    <article v-for="p in products" :key="p.product_id" class="card">
      <img v-if="p.image_url" :src="p.image_url" :alt="p.name" loading="lazy" />
      <div class="card-body">
        <span class="badge">
          <template v-if="showRank">{{ p.rank }}위</template><template v-if="showRank && p.is_rocket"> · </template>
          <template v-if="p.is_rocket">로켓</template>
        </span>
        <h4>{{ p.name }}</h4>
        <strong>{{ p.price.toLocaleString("ko-KR") }}원</strong>

        <button
          v-if="!shortLinks[p.partner_url]"
          type="button"
          class="primary write"
          :disabled="busy[p.partner_url]"
          @click="makeLink(p)"
        >
          {{ busy[p.partner_url] ? "만드는 중…" : "딥링크 만들고 복사" }}
        </button>
        <div v-else class="short-link">
          <a :href="shortLinks[p.partner_url]" target="_blank" rel="noopener noreferrer">{{ shortLinks[p.partner_url] }}</a>
          <div class="card-actions">
            <button type="button" @click="copy(p.partner_url, withDisclosure(p, shortLinks[p.partner_url]))">
              {{ copied === p.partner_url ? "복사됨 ✓" : "링크+고지문" }}
            </button>
            <button type="button" @click="copy(`only:${p.partner_url}`, shortLinks[p.partner_url])">
              {{ copied === `only:${p.partner_url}` ? "복사됨 ✓" : "링크만" }}
            </button>
          </div>
        </div>
        <p v-if="errors[p.partner_url]" class="error">{{ errors[p.partner_url] }}</p>

        <button v-if="writable" type="button" class="write" @click="$emit('write', p)">콘텐츠 초안</button>
        <PickButton :product="p" />
        <div class="card-actions">
          <a :href="p.partner_url" target="_blank" rel="noopener noreferrer">상품 보기</a>
        </div>
      </div>
    </article>
  </div>
  <p v-if="copied === 'failed'" class="error">자동 복사가 안 됐어요. 복사 버튼을 다시 눌러주세요.</p>
</template>
