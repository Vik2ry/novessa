import { ArrowRight, Building2, CreditCard, Landmark, QrCode, Smartphone } from "lucide-react";

const methods = [
  {
    id: "card",
    label: "Credit or Debit Card",
    detail: "Visa, Mastercard, Verve, and American Express.",
    icon: CreditCard
  },
  {
    id: "bank_transfer",
    label: "Bank Transfer",
    detail: "Get a dedicated account number and transfer from any Nigerian bank.",
    icon: Landmark
  },
  {
    id: "bank",
    label: "Pay with Bank",
    detail: "Pay directly from your bank account in a few taps.",
    icon: Building2
  },
  {
    id: "ussd",
    label: "USSD",
    detail: "Dial the short code from the phone linked to your bank account.",
    icon: Smartphone
  },
  {
    id: "qr",
    label: "QR Code",
    detail: "Scan with your banking app to complete the payment.",
    icon: QrCode
  }
] as const;

export function DonationPaymentSelector({
  checkoutUrl,
  summaryLine,
  impactLine
}: {
  checkoutUrl: string;
  summaryLine: string;
  impactLine: string;
}) {
  return (
    <div className="paymentFlowGrid">
      <section className="panel">
        <div className="sectionCopy">
          <p className="eyebrow">Donation Flow</p>
          <h1>Select Payment Method</h1>
          <p>Every Paystack payment option is available - pick the one you prefer on the secure checkout.</p>
        </div>

        <div className="paymentMethodList">
          {methods.map((item) => {
            const Icon = item.icon;
            return (
              <div className="paymentMethod" key={item.id}>
                <div className="paymentMethodIcon">
                  <Icon size={18} />
                </div>
                <div>
                  <strong>{item.label}</strong>
                  <p>{item.detail}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <aside className="panel summaryPanel">
        <h2>Donation Summary</h2>
        <div className="summaryRows">
          <div>
            <span>Support Type</span>
            <strong>{summaryLine}</strong>
          </div>
          <div>
            <span>Impact</span>
            <strong>{impactLine}</strong>
          </div>
        </div>
        <a className="button buttonPrimary buttonFull" href={checkoutUrl}>
          Continue to Payment <ArrowRight size={16} />
        </a>
        <p className="formMeta">Your secure checkout is processed by Paystack, where you choose and confirm your payment method.</p>
      </aside>
    </div>
  );
}
