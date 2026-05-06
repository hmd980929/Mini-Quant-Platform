<template>
  <div class="page-card">
    <h2 class="page-title">回测结果</h2>

    <a-empty v-if="!result" description="暂无回测结果，请先在策略回测页运行一次回测" />

    <template v-else>
      <div class="result-header">
        <div>
          <h3>{{ result.symbol }} ｜ {{ result.strategy_name }}</h3>
          <p class="muted">回测区间：{{ result.start_date }} ~ {{ result.end_date }}</p>
        </div>
        <a-tag color="blue">任务 ID：{{ result.task_id }}</a-tag>
      </div>

      <div class="metric-grid" style="margin-top: 16px;">
        <MetricCard label="初始资金" :value="money(result.initial_cash)" />
        <MetricCard label="最终资金" :value="money(result.final_equity)" />
        <MetricCard label="总收益率" :value="percent(result.total_return)" />
        <MetricCard label="年化收益率" :value="percent(result.annual_return)" />
        <MetricCard label="最大回撤" :value="percent(result.max_drawdown)" />
        <MetricCard label="胜率" :value="percent(result.win_rate)" />
        <MetricCard label="交易次数" :value="result.trade_count" />
        <MetricCard label="资金曲线点数" :value="result.equity_curve.length" />
      </div>

      <a-divider />

      <h3>资金曲线</h3>
      <EquityChart :data="result.equity_curve" />

      <a-divider />

      <h3>价格与均线</h3>
      <PriceChart :data="result.chart_data" />

      <a-divider />

      <h3>交易明细</h3>
      <TradeTable :data="result.trades" />
    </template>
  </div>
</template>

<script setup lang="ts">
import MetricCard from '../components/MetricCard.vue'
import EquityChart from '../components/EquityChart.vue'
import PriceChart from '../components/PriceChart.vue'
import TradeTable from '../components/TradeTable.vue'
import type { BacktestResult } from '../types'

defineProps<{
  result: BacktestResult | null
}>()

function money(value: number) {
  return `¥${Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 })}`
}

function percent(value: number) {
  return `${(Number(value) * 100).toFixed(2)}%`
}
</script>

<style scoped>
.result-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.result-header h3 {
  margin: 0 0 6px;
  font-size: 18px;
}
</style>
