import aiohttp
import asyncio
import logging

class AlbionAPI:
    BASE_URL = "https://gameinfo.albiononline.com/api/gameinfo"

    def __init__(self):
        self.logger = logging.getLogger("AlbionAPI")

    async def get_player_info(self, ign: str):
        """
        Fetches player information from the Albion Online API.
        Retries on 502/504 errors.
        """
        url = f"{self.BASE_URL}/search?q={ign}"
        retries = 3
        delay = 1

        async with aiohttp.ClientSession() as session:
            for attempt in range(retries):
                try:
                    async with session.get(url) as response:
                        if response.status == 200:
                            data = await response.json()
                            # The search endpoint returns a list of matches.
                            # We need to find the exact match for the IGN.
                            players = data.get('players', [])
                            for player in players:
                                if player['Name'].lower() == ign.lower():
                                    return player
                            return None # Player not found in search results
                        elif response.status in [502, 504]:
                            self.logger.warning(f"Albion API {response.status} error. Retrying in {delay}s...")
                            await asyncio.sleep(delay)
                            delay *= 2 # Exponential backoff
                        else:
                            self.logger.error(f"Albion API error: {response.status}")
                            return None
                except Exception as e:
                    self.logger.error(f"Exception fetching player info: {e}")
                    return None
            
            self.logger.error("Max retries reached for Albion API.")
            return None

    async def get_player_stats(self, player_id: str):
        """
        Fetches detailed player stats using the player ID.
        Useful if we need more than what the search endpoint provides.
        """
        url = f"{self.BASE_URL}/players/{player_id}"
        retries = 3
        delay = 1

        async with aiohttp.ClientSession() as session:
            for attempt in range(retries):
                try:
                    async with session.get(url) as response:
                        if response.status == 200:
                            return await response.json()
                        elif response.status in [502, 504]:
                            self.logger.warning(f"Albion API {response.status} error. Retrying in {delay}s...")
                            await asyncio.sleep(delay)
                            delay *= 2
                        else:
                            self.logger.error(f"Albion API error: {response.status}")
                            return None
                except Exception as e:
                    self.logger.error(f"Exception fetching player stats: {e}")
                    return None
            return None
