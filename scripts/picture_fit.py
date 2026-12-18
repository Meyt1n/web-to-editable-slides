"""Normalized crop alignment, shared by new scenes and local picture edits."""
import math


def validate_fit(fit):
    if not isinstance(fit,dict) or fit.get('mode','contain') not in ('cover','contain'):
        raise ValueError('Unsupported image fit')
    anchor = fit.get('anchor',[.5,.5])
    if (not isinstance(anchor,list) or len(anchor)!=2 or
            any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in anchor)):
        raise ValueError('Image anchor must be [x,y] in the unit square')
    if 'anchor' in fit and fit.get('mode')!='cover':
        raise ValueError('Crop anchor is only supported with cover')
    return anchor


def crop_cover(picture, iw, ih, w, h, fit):
    """0 keeps the leading edge, 1 the trailing edge, 0.5 centers the crop."""
    ax,ay = validate_fit(fit)
    if min(iw,ih,w,h)<=0:
        raise ValueError('Invalid picture dimensions')
    dx = max(0,1-w*ih/(h*iw))
    dy = max(0,1-h*iw/(w*ih))
    picture.crop_left, picture.crop_right = dx*ax, dx*(1-ax)
    picture.crop_top, picture.crop_bottom = dy*ay, dy*(1-ay)
