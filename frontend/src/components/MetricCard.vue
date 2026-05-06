<template>
  <div class="metric-card">
    <div class="label">{{ label }}</div>
    <div class="value">{{ value }}</div>
    <div v-if="desc" class="desc">{{ desc }}</div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  label: string
  value: string | number
  desc?: string
}>()
</script>

<style scoped>
.metric-card {
  padding: 18px;
  border-radius: 16px;
  background: linear-gradient(135deg, #ffffff, #f8fbff);
  border: 1px solid #edf0f7;
}

.label {
  color: #667085;
  font-size: 13px;
  margin-bottom: 8px;
}

.value {
  color: #111827;
  font-size: 26px;
  font-weight: 800;
}

.desc {
  margin-top: 6px;
  color: #98a2b3;
  font-size: 12px;
}
</style>
