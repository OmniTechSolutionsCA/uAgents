"""
This module contains the protocol specification for structured agent negotiation.

The protocol defines a small state machine for requesting a price, making and
countering offers, accepting or declining an offer, and recording the agreed
terms.

Typical flow::

    QuoteRequest -> QuoteResponse -> Offer -> CounterOffer -> AcceptOffer
        -> DealAgreement

    Any request, quote, offer, or counteroffer can be answered with
    DeclineRequest.

Semantics:

- Prices are nonnegative integers in whole units of ``currency``. ``currency``
  is a string so it can interoperate with payment protocols (default:
  ``"credits"``).
- ``expires_at`` is a Unix timestamp in seconds. Receivers should reject expired
  quotes, offers, and counteroffers.
- ``AcceptOffer`` echoes the exact ``price`` and ``currency`` being accepted so
  a stale acceptance cannot match a newer counteroffer.
- Private limits (such as a buyer's maximum budget or a seller's minimum price)
  do not belong on the wire; agents keep them local.
- ``DealAgreement`` records agreed terms only. Payment, delivery, and escrow are
  separate concerns and use other protocols or application logic.
"""

from uagents_core.models import Model
from uagents_core.protocol import ProtocolSpecification


class QuoteRequest(Model):
    request_id: str
    service: str
    details: str = ""
    currency: str = "credits"
    expires_at: int


class QuoteResponse(Model):
    request_id: str
    quote_id: str
    seller: str
    service: str
    price: int
    currency: str = "credits"
    expires_at: int


class Offer(Model):
    negotiation_id: str
    service: str
    price: int
    currency: str = "credits"
    expires_at: int


class CounterOffer(Model):
    negotiation_id: str
    price: int
    currency: str = "credits"
    expires_at: int


class AcceptOffer(Model):
    negotiation_id: str
    price: int
    currency: str = "credits"


class DeclineRequest(Model):
    # ID of the QuoteRequest, QuoteResponse, Offer, or CounterOffer being declined.
    reference_id: str
    reason: str = ""


class DealAgreement(Model):
    agreement_id: str
    negotiation_id: str
    buyer: str
    seller: str
    service: str
    price: int
    currency: str = "credits"
    accepted_at: int
    expires_at: int
    # Optional application-level extensions such as signed receipts.
    metadata: dict[str, str] | None = None


negotiation_protocol_spec = ProtocolSpecification(
    name="AgentNegotiationProtocol",
    version="0.1.0",
    interactions={
        QuoteRequest: {QuoteResponse, DeclineRequest},
        QuoteResponse: {Offer, DeclineRequest},
        Offer: {CounterOffer, AcceptOffer, DeclineRequest},
        CounterOffer: {Offer, AcceptOffer, DeclineRequest},
        AcceptOffer: {DealAgreement},
        DealAgreement: set(),
        DeclineRequest: set(),
    },
    roles={
        "seller": {
            QuoteRequest,
            Offer,
            AcceptOffer,
            DealAgreement,
            DeclineRequest,
        },
        "buyer": {
            QuoteResponse,
            CounterOffer,
            AcceptOffer,
            DealAgreement,
            DeclineRequest,
        },
    },
)
