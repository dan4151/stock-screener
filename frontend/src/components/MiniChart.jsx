import React from 'react'
import { LineChart, Line, ResponsiveContainer } from 'recharts'

export default function MiniChart({ data, positive }) {
  if (!data || data.length === 0) {
    return <div className="w-20 h-8 rounded opacity-20 bg-border" />
  }
  const color = positive ? '#00e89d' : '#ff4d6a'
  const chartData = data.map((v, i) => ({ v }))

  return (
    <div style={{ width: 80, height: 32 }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData}>
          <Line
            type="monotone"
            dataKey="v"
            stroke={color}
            strokeWidth={1.5}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
