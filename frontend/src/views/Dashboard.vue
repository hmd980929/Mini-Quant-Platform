<template>
  <div class="page-card">
    <h2 class="page-title">数据概览</h2>
    <p class="muted">这是一个学习版量化交易平台，支持历史回测和本地 CSV 行情回放式模拟实盘；不会连接券商，也不会真实下单。</p>

    <div class="metric-grid" style="margin-top: 18px;">
      <MetricCard label="平台定位" value="MVP" desc="学习 / 演示 / 策略验证" />
      <MetricCard label="内置策略" value="双均线" desc="MA Cross Strategy" />
      <MetricCard label="交易模式" value="回测 + 模拟" desc="Paper Trading" />
      <MetricCard label="数据来源" value="CSV" desc="本地上传历史行情" />
    </div>

    <a-divider />

    <a-steps :current="-1" direction="vertical">
      <a-step title="上传行情 CSV" description="进入行情数据页，上传包含 date、open、high、low、close、volume 的 CSV。内置示例 000001 也可直接用于模拟实盘体验。" />
      <a-step title="运行历史回测" description="进入策略回测页，选择标的和双均线参数，查看资金曲线、最大回撤、胜率和交易明细。" />
      <a-step title="启动模拟实盘" description="进入模拟实盘页，重置模拟账户，然后单步或连续回放 K 线。" />
      <a-step title="查看模拟订单" description="系统会生成本地模拟委托、模拟成交、持仓、资金曲线，不会触发任何真实交易。" />
    </a-steps>
  </div>
</template>

<script setup lang="ts">
import MetricCard from '../components/MetricCard.vue'
</script>
