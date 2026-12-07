<script setup>
import { CATEGORIES } from "../categories";

defineProps({ activeId: { type: Number, default: null } });
defineEmits(["select"]);
</script>

<template>
  <nav class="sidebar" aria-label="카테고리">
    <h2>☰ 카테고리 베스트</h2>
    <ul>
      <li v-for="category in CATEGORIES" :key="category.id">
        <button type="button" :class="{ active: category.id === activeId }" @click="$emit('select', category)">
          <i aria-hidden="true">{{ category.icon }}</i>{{ category.name }}
        </button>
      </li>
    </ul>
  </nav>
</template>
