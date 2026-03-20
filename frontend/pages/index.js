import { useEffect, useState } from 'react'

export default function Home() {
  const [data, setData] = useState(null)

  useEffect(() => {
    fetch('http://localhost:8000/flight')
      .then((r) => r.json())
      .then(setData)
      .catch(() => setData({ error: 'Unable to fetch' }))
  }, [])

  return (
    <div style={{ padding: 24, fontFamily: 'Arial, sans-serif' }}>
      <h1>AI Travel Dashboard</h1>

      <section style={{ marginTop: 16 }}>
        <h2>Latest Flight Recommendation</h2>
        <pre style={{ background: '#f6f8fa', padding: 12 }}>{JSON.stringify(data, null, 2)}</pre>
      </section>
    </div>
  )
}
