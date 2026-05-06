<template>
  <a-layout class="app-layout">
    <a-layout-sider breakpoint="lg" collapsed-width="0" class="sider">
      <div class="logo">
        <div class="logo-icon">Q</div>
        <div>
          <div class="logo-title">Mini Quant</div>
          <div class="logo-subtitle">量化回测平台</div>
        </div>
      </div>

      <a-menu v-model:selectedKeys="selectedKeys" theme="dark" mode="inline" @click="onMenuClick">
        <a-menu-item key="dashboard">数据概览</a-menu-item>
        <a-menu-item key="market">行情数据</a-menu-item>
        <a-menu-item key="backtest">策略回测</a-menu-item>
        <a-menu-item key="result">回测结果</a-menu-item>
        <a-menu-item key="history">回测历史</a-menu-item>
        <a-menu-item key="paper">模拟实盘</a-menu-item>
      </a-menu>
    </a-layout-sider>

    <a-layout>
      <a-layout-header class="header">
        <div>
          <strong>Mini Quant Platform</strong>
          <span class="header-subtitle">学习版 / 回测 + 模拟实盘 / 不真实下单</span>
        </div>
        <a-tag color="orange">Paper Trading</a-tag>
      </a-layout-header>

      <a-layout-content class="content">
        <Dashboard v-if="currentPage === 'dashboard'" />
        <MarketData v-if="currentPage === 'market'" />
        <BacktestConfig v-if="currentPage === 'backtest'" @completed="handleCompleted" />
        <BacktestResult v-if="currentPage === 'result'" :result="currentResult" />
        <TaskHistory v-if="currentPage === 'history'" />
        <PaperTrading v-if="currentPage === 'paper'" />
      </a-layout-content>
    </a-layout>
  </a-layout>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import Dashboard from './views/Dashboard.vue'
import MarketData from './views/MarketData.vue'
import BacktestConfig from './views/BacktestConfig.vue'
import BacktestResult from './views/BacktestResult.vue'
import TaskHistory from './views/TaskHistory.vue'
import PaperTrading from './views/PaperTrading.vue'
import type { BacktestResult as BacktestResultType } from './types'

const currentPage = ref('dashboard')
const selectedKeys = ref<string[]>(['dashboard'])
const currentResult = ref<BacktestResultType | null>(null)

function onMenuClick(info: { key: string }) {
  currentPage.value = info.key
}

function handleCompleted(result: BacktestResultType) {
  currentResult.value = result
  currentPage.value = 'result'
  selectedKeys.value = ['result']
}
</script>

<style scoped>
.app-layout {
  min-height: 100vh;
}

.sider {
  box-shadow: 6px 0 24px rgba(15, 23, 42, 0.12);
}

.logo {
  height: 76px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 18px;
  color: #fff;
}

.logo-icon {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #1677ff;
  font-size: 20px;
  font-weight: 800;
}

.logo-title {
  font-size: 16px;
  font-weight: 800;
  line-height: 1.2;
}

.logo-subtitle {
  color: rgba(255, 255, 255, 0.66);
  font-size: 12px;
  margin-top: 2px;
}

.header {
  height: 64px;
  padding: 0 24px;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 6px 18px rgba(15, 23, 42, 0.04);
}

.header-subtitle {
  margin-left: 12px;
  color: #667085;
  font-size: 13px;
}

.content {
  padding: 24px;
}
</style>
