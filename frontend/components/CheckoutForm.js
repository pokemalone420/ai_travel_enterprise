import { useState } from 'react'
import { CardElement, useStripe, useElements } from '@stripe/react-stripe-js'

export default function CheckoutForm({ clientSecret }) {
  const stripe = useStripe()
  const elements = useElements()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)

    if (!stripe || !elements) return

    const card = elements.getElement(CardElement)

    const { error: confirmError, paymentIntent } = await stripe.confirmCardPayment(clientSecret, {
      payment_method: { card }
    })

    if (confirmError) {
      setError(confirmError.message)
    } else {
      console.log('PaymentIntent:', paymentIntent)
      alert('Payment complete')
    }

    setLoading(false)
  }

  return (
    <form onSubmit={handleSubmit} style={{ maxWidth: 420 }}>
      <CardElement />
      {error && <div style={{ color: 'red' }}>{error}</div>}
      <button type="submit" disabled={!stripe || loading} style={{ marginTop: 12 }}>
        {loading ? 'Processing…' : 'Pay'}
      </button>
    </form>
  )
}
