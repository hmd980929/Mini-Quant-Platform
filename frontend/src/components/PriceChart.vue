<template>
  <div ref="chartRef" class="chart"></div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import type { ChartItem } from '../types'

const props = defineProps<{
  data: ChartItem[]
}>()

const chartRef = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null

function renderChart() {
  if (!chartRef.value) return
  if (!chart) {
    chart = echarts.init(chartRef.value)
  }

  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['收盘价', '短均线', '长均线'] },
    grid: { left: 48, right: 24, top: 48, bottom: 40 },
    xAxis: { type: 'category', data: props.data.map(item => item.date), boundaryGap: false },
    yAxis: { type: 'value', scale: true },
    series: [
      {
        name: '收盘价',
        type: 'line',
        showSymbol: false,
        data: props.data.map(item => item.close)
      },
      {
        name: '短均线',
        type: 'line',
        showSymbol: false,
        data: props.data.map(item => item.short_ma)
      },
      {
        name: '长均线',
        type: 'line',
        showSymbol: false,
        data: props.data.map(item => item.long_ma)
      }
    ]
  })
}

function resizeChart() {
  chart?.resize()
}

onMounted(() => {
  renderChart()
  window.addEventListener('resize', resizeChart)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeChart)
  chart?.dispose()
})

watch(() => props.data, renderChart, { deep: true })
</script>

<style scoped>
.chart {
  width: 100%;
  height: 360px;
}
</style>
