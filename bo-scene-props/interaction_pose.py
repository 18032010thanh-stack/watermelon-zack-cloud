"""Compact seated pose for narrow interaction spaces, reusing the author sit.
Use only where the default pose has measured fit failure. Actor scale unchanged.
Actual avatar accessories, hand contact, ingress and egress still require shot QA.
"""
import sit

def compact_sit(actor,t,seat,scene=None,face=None):
    end=sit.sit(actor,t,seat=dict(seat,box=False),scene=scene,face=face)
    actor.move(end,.25,{"arms.raise":4,"arms.swing":45,"legs.twist":0},ease="smooth")
    return end+.25
