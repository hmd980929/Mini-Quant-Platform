<template><div ref="chartRef" class="chart"></div></template>
<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import type { EquityItem } from '../types'
const props = defineProps<{ data: EquityItem[] }>()
const chartRef = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null
function renderChart() {
  if (!chartRef.value) return
  if (!chart) chart = echarts.init(chartRef.value)
  chart.setOption({ tooltip: { trigger: 'axis' }, grid: { left: 48, right: 24, top: 36, bottom: 40 }, xAxis: { type: 'category', data: props.data.map(i => i.date), boundaryGap: false }, yAxis: { type: 'value', scale: true }, series: [{ name: '总资产', type: 'line', smooth: true, showSymbol: false, areaStyle: {}, data: props.data.map(i => i.total_equity) }] })
}
function resizeChart() { chart?.resize() }
onMounted(() => { renderChart(); window.addEventListener('resize', resizeChart) })
onBeforeUnmount(() => { window.removeEventListener('resize', resizeChart); chart?.dispose() })
watch(() => props.data, renderChart, { deep: true })
</script>
<style scoped>.chart { width: 100%; height: 360px; }</style>
