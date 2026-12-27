"""Which scene each shot is filmed in."""
import kitchen
import quiet
import station
import street

BUILD = {
    'home': lambda: kitchen.build(False),
    'platform': station.build,
    'blitz': street.blitz,
    'winter': street.winter,
    'candles': quiet.candles,
    'ruin': lambda: kitchen.build(True),
    'field': quiet.field,
}
