from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict

app = FastAPI()

FACES = ['A','2','3','4','5','6','7','8','9','10','J','Q','K']
VALUE_MAP = {'A':1,'2':2,'3':3,'4':4,'5':5,'6':6,'7':7,'8':8,'9':9,'10':10,'J':10,'Q':10,'K':10}

class Rules(BaseModel):
    dealer_hits_soft_17: bool = False

class RequestPayload(BaseModel):
    num_decks: int = 6
    seen_cards: List[str] = []
    player_hand: List[str]
    dealer_upcard: str
    rules: Rules = Rules()

def full_deck_counts(num_decks: int):
    return {f: 4 * num_decks for f in FACES}

def remove_seen(counts, seen):
    for c in seen:
        if c in counts:
            counts[c] -= 1

def hand_best(cards):
    total = 0
    aces = 0
    for c in cards:
        if c == 'A':
            aces += 1
            total += 1
        else:
            total += VALUE_MAP[c]

    best = total
    for _ in range(aces):
        if best + 10 <= 21:
            best += 10

    return best

def prob_dist(counts):
    total = sum(counts.values())
    return {f: counts[f] / total for f in FACES}

@app.post("/recommend")
def recommend(payload: RequestPayload, x_api_key: Optional[str] = Header(None)):

    if x_api_key != "12345":
        raise HTTPException(status_code=401, detail="Invalid key")

    counts = full_deck_counts(payload.num_decks)
    remove_seen(counts, payload.seen_cards)
    remove_seen(counts, payload.player_hand)
    remove_seen(counts, [payload.dealer_upcard])

    dist = prob_dist(counts)

    player_val = hand_best(payload.player_hand)

    bust_prob = sum(dist[f] for f in dist if VALUE_MAP[f] + (player_val if player_val <= 11 else 0) > 21)

    recommended = "hit" if bust_prob < 0.5 else "stand"

    return {
        "player_value": player_val,
        "probabilities": dist,
        "prob_bust_if_hit": bust_prob,
        "recommended_action": recommended
    }
