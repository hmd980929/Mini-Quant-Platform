<template>
  <div class="page-card">
    <h2 class="page-title">数据概览</h2>
    <p class="muted">学习版量化交易平台：支持 CSV 回测、AkShare 真实行情快照、AkShare 历史日 K 拉取、行情回放式模拟实盘。不会连接券商，也不会真实下单。</p>
    <div class="metric-grid top-gap">
      <MetricCard label="当前版本" value="v1.2" desc="真实行情数据版" />
      <MetricCard label="行情源" value="AkShare" desc="实时快照 / 历史日K" />
      <MetricCard label="交易模式" value="模拟" desc="Paper Trading" />
      <MetricCard label="安全边界" value="不下单" desc="本地模拟成交" />
    </div>
    <a-divider />
    <a-steps :current="-1" direction="vertical">
      <a-step title="真实行情" description="进入真实行情页，输入 A 股代码获取 AkShare 实时行情快照，也可以拉取历史日 K 保存成本地行情文件。" />
      <a-step title="历史回测" description="用上传或拉取到本地的日 K 数据运行双均线回测。" />
      <a-step title="模拟实盘" description="用本地历史行情逐根回放，生成模拟订单、模拟成交、持仓和资金曲线。" />
      <a-step title="仍然不接券商" description="本版本不包含真实交易接口，不会操作真实资金。" />
    </a-steps>
  </div>
</template>
<script setup lang="ts">
import MetricCard from '../components/MetricCard.vue'
</script>
