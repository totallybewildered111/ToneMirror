<template>
  <div class="tendency-chart card">
    <h3 class="section-title">认知倾向分析</h3>
    <p class="chart-note text-secondary">
      数值越接近外侧，表示文本越倾向于该维度的第二极。数值居中不代表"更好"，仅反映表达特征。
    </p>
    <div class="chart-container">
      <v-chart :option="chartOption" autoresize style="height: 380px;" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { RadarChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { TendencyResult } from '../types/analysis'

use([RadarChart, TitleComponent, TooltipComponent, LegendComponent, CanvasRenderer])

const props = defineProps<{
  tendencies: TendencyResult
}>()

const dimensionLabels = [
  '事实 / 推断',
  '行为 / 人格',
  '个体 / 群体',
  '协商 / 对抗',
  '具体 / 抽象',
  '解决 / 宣泄',
  '开放 / 定罪',
]

const dimensionKeys: (keyof TendencyResult)[] = [
  'fact_inference',
  'behavior_personality',
  'individual_group',
  'cooperation_conflict',
  'specific_abstract',
  'solution_venting',
  'open_judgment',
]

const chartOption = computed(() => {
  const values = dimensionKeys.map((key) => props.tendencies[key])

  return {
    tooltip: {
      trigger: 'item',
      formatter: (params: { value?: number[] }) => {
        if (!params.value) return ''
        let html = '<div style="font-size:13px;line-height:1.8">'
        dimensionLabels.forEach((label, i) => {
          html += `<div>${label}：<strong>${params.value![i]}</strong></div>`
        })
        html += '</div>'
        return html
      },
    },
    radar: {
      indicator: dimensionLabels.map((name) => ({
        name,
        max: 100,
        min: 0,
      })),
      shape: 'polygon',
      splitNumber: 4,
      axisName: {
        color: '#475569',
        fontSize: 12,
      },
      splitArea: {
        areaStyle: {
          color: ['rgba(37, 99, 235, 0.02)', 'rgba(37, 99, 235, 0.04)', 'rgba(37, 99, 235, 0.02)', 'rgba(37, 99, 235, 0.04)'],
        },
      },
      splitLine: {
        lineStyle: { color: '#e2e8f0' },
      },
      axisLine: {
        lineStyle: { color: '#e2e8f0' },
      },
    },
    series: [
      {
        type: 'radar',
        data: [
          {
            value: values,
            name: '认知倾向',
            areaStyle: {
              color: 'rgba(37, 99, 235, 0.12)',
            },
            lineStyle: {
              color: '#2563eb',
              width: 2,
            },
            itemStyle: {
              color: '#2563eb',
            },
            symbol: 'circle',
            symbolSize: 6,
          },
        ],
      },
    ],
  }
})
</script>

<style scoped>
.tendency-chart {
  padding: 24px;
}

.chart-note {
  font-size: 0.8rem;
  margin-bottom: 12px;
  margin-top: -8px;
}

.chart-container {
  width: 100%;
  max-width: 500px;
  margin: 0 auto;
}
</style>
