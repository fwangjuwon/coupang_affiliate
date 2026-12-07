<script setup>
import { inject, onMounted, ref } from "vue";
import { addPick, isPicked, loadPage, page, removePick } from "../publicPage";

const props = defineProps({ product: { type: Object, required: true } });
const busy = ref(false);
const group = inject("pickGroup", null);
const error = ref("");

async function toggle() {
  busy.value = true;
  error.value = "";
  try {
    if (isPicked(props.product.product_id)) await removePick(props.product.product_id);
    else await addPick(props.product, group?.value ?? "");
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}

onMounted(() => {
  if (!page.value) loadPage();
});
</script>

<template>
  <button type="button" class="pick-button" :class="{ on: isPicked(product.product_id) }" :disabled="busy" @click="toggle">
    {{ busy ? "처리 중…" : isPicked(product.product_id) ? "★ 픽 빼기" : "☆ 복래집사 픽" }}
  </button>
  <small v-if="error" class="error">{{ error }}</small>
</template>
