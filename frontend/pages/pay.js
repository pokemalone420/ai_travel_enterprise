import { useEffect, useState } from 'react'
import { loadStripe } from '@stripe/stripe-js'
import { Elements } from '@stripe/react-stripe-js'
import CheckoutForm from '../components/CheckoutForm'

export default function Pay() {
  const [clientSecret, setClientSecret] = useState(null)
  const [stripePromise, setStripePromise] = useState(null)

  useEffect(() => {
    // fetch a payment intent from backend
    fetch('http://localhost:8000/pay', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ amount: 12.5 }) })
      .then(r => r.json())
      .then(data => {
        setClientSecret(data.client_secret || data.client_secret)
      })

    // load publishable key from env (replace or proxy as needed)
    const pk = process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE || 'pk_test_...'
    setStripePromise(loadStripe(pk))
  }, [])

  return (
    <div style={{ padding: 24 }}>
      <h1>Checkout</h1>
      {clientSecret && stripePromise ? (
        <Elements stripe={stripePromise} options={{ clientSecret }}>
          <CheckoutForm clientSecret={clientSecret} />
        </Elements>
      ) : (
        <p>Preparing checkout…</p>
      )}
    </div>
  )
}
