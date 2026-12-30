import asyncio
from aegis.data.economic_feed import EconomicFeedEngine
async def test():
    f = EconomicFeedEngine(None)
    res = await f.fetch_events()
    print(f'Fetched {len(res)} events.')
    if res:
        print(res[0])
asyncio.run(test())
