<template>
  <div class="page-card">
    <h2 class="page-title">行情数据</h2>

    <a-alert
      message="CSV 字段要求：date, open, high, low, close, volume"
      type="info"
      show-icon
      style="margin-bottom: 16px;"
    />

    <a-form layout="inline" @submit.prevent>
      <a-form-item label="标的代码">
        <a-input v-model:value="symbol" placeholder="例如 000001" style="width: 180px" />
      </a-form-item>
      <a-form-item label="CSV 文件">
        <input type="file" accept=".csv" @change="onFileChange" />
      </a-form-item>
      <a-form-item>
        <a-button type="primary" :loading="uploading" @click="handleUpload">上传</a-button>
      </a-form-item>
    </a-form>

    <a-divider />

    <h3>已上传标的</h3>
    <a-table
      :columns="fileColumns"
      :data-source="marketFiles"
      :loading="loading"
      row-key="symbol"
      :pagination="false"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.dataIndex === 'action'">
          <a-button type="link" @click="loadPreview(record.symbol)">预览</a-button>
        </template>
      </template>
    </a-table>

    <template v-if="previewRows.length">
      <a-divider />
      <h3>行情预览：{{ previewSymbol }}</h3>
      <a-table
        :columns="previewColumns"
        :data-source="previewRows"
        row-key="date"
        :pagination="false"
        size="small"
      />
    </template>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import { getMarketFiles, getMarketPreview, uploadMarketFile } from '../api/market'
import type { MarketFile } from '../types'

const symbol = ref('000001')
const selectedFile = ref<File | null>(null)
const uploading = ref(false)
const loading = ref(false)
const marketFiles = ref<MarketFile[]>([])
const previewRows = ref<any[]>([])
const previewSymbol = ref('')

const fileColumns = [
  { title: '标的代码', dataIndex: 'symbol' },
  { title: '文件名', dataIndex: 'filename' },
  { title: '数据行数', dataIndex: 'row_count' },
  { title: '开始日期', dataIndex: 'start_date' },
  { title: '结束日期', dataIndex: 'end_date' },
  { title: '更新时间', dataIndex: 'updated_at' },
  { title: '操作', dataIndex: 'action' }
]

const previewColumns = [
  { title: '日期', dataIndex: 'date' },
  { title: '开盘', dataIndex: 'open' },
  { title: '最高', dataIndex: 'high' },
  { title: '最低', dataIndex: 'low' },
  { title: '收盘', dataIndex: 'close' },
  { title: '成交量', dataIndex: 'volume' }
]

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  selectedFile.value = input.files?.[0] || null
}

async function loadFiles() {
  loading.value = true
  try {
    marketFiles.value = await getMarketFiles()
  } catch (error: any) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

async function handleUpload() {
  if (!symbol.value.trim()) {
    message.warning('请输入标的代码')
    return
  }
  if (!selectedFile.value) {
    message.warning('请选择 CSV 文件')
    return
  }

  uploading.value = true
  try {
    await uploadMarketFile(symbol.value.trim(), selectedFile.value)
    message.success('上传成功')
    await loadFiles()
  } catch (error: any) {
    message.error(error.message)
  } finally {
    uploading.value = false
  }
}

async function loadPreview(targetSymbol: string) {
  try {
    previewRows.value = await getMarketPreview(targetSymbol)
    previewSymbol.value = targetSymbol
  } catch (error: any) {
    message.error(error.message)
  }
}

onMounted(loadFiles)
</script>
