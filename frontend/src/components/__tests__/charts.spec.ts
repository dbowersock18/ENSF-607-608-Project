import { describe, it, expect } from 'vitest'

import { mount } from '@vue/test-utils'
import StatTile from '../charts/StatTile.vue'
import StackedColumnChart from '../charts/StackedColumnChart.vue'
import { niceTicks } from '../charts/chartUtils'

describe('niceTicks', () => {
  it('rounds the maximum up to a clean step', () => {
    expect(niceTicks(6020)).toEqual([0, 2000, 4000, 6000, 8000])
  })

  it('starts from a custom minimum', () => {
    expect(niceTicks(80, 4, 40)).toEqual([40, 50, 60, 70, 80])
  })
})

describe('StatTile', () => {
  it('colors a decrease as good when lower is better', () => {
    const wrapper = mount(StatTile, {
      props: {
        label: 'Disposed',
        value: '24 kg',
        delta: -3.1,
        deltaText: '22.6%',
        upIsGood: false,
      },
    })
    expect(wrapper.text()).toContain('24 kg')
    expect(wrapper.find('.change').classes()).toContain('good')
  })
})

describe('StackedColumnChart', () => {
  it('draws one segment per series per column', () => {
    const wrapper = mount(StackedColumnChart, {
      props: {
        labels: ['Jan', 'Feb'],
        series: [
          { key: 'a', name: 'A', color: 'red', values: [10, 20] },
          { key: 'b', name: 'B', color: 'blue', values: [5, 5] },
        ],
      },
    })
    expect(wrapper.findAll('path')).toHaveLength(4)
  })
})
