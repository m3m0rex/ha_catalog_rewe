"""Einrichtung über die Oberfläche."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from pathlib import Path
from typing import Any

from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    FileSelector,
    FileSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
)
import voluptuous as vol

from . import certs
from .api import CatalogAccessDenied, CatalogAuthError, CatalogError, ReweClient
from .card import async_set_card, card_enabled
from .const import (
    CONF_CARD,
    CONF_CERTIFICATE,
    CONF_FOLDER,
    CONF_INTERVAL,
    CONF_KEY,
    CONF_MARKET_ID,
    CONF_PROVIDER,
    CONF_QUERY,
    CONF_SERVICE_POINT,
    CONF_TYPE,
    CONF_WATCH,
    DEFAULT_ALDI_SERVICE_POINT,
    DEFAULT_FOLDER,
    DEFAULT_INTERVAL,
    DOMAIN,
    MARKET_PROVIDERS,
    MAX_INTERVAL,
    MIN_INTERVAL,
    PROVIDER_ALDI_NORD,
    PROVIDER_ALDI_SUED,
    PROVIDER_DENNREE,
    PROVIDER_EDEKA,
    PROVIDER_GLOBUS,
    PROVIDER_KAUFLAND,
    PROVIDER_LIDL,
    PROVIDER_NORMA,
    PROVIDER_PENNY,
    PROVIDER_REWE,
    TYPE_BONUS,
    TYPE_MARKET,
)
from .providers import edeka, globus, kaufland

MAX_PEM_BYTES = 64 * 1024
CERT_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_CERTIFICATE): FileSelector(FileSelectorConfig(accept=".pem,.crt,.cer")),
        vol.Required(CONF_KEY): FileSelector(FileSelectorConfig(accept=".key,.pem")),
    }
)


def _import_certificate(hass: HomeAssistant, cert_id: str, key_id: str) -> None:
    contents = []
    for file_id in (cert_id, key_id):
        with process_uploaded_file(hass, file_id) as path:
            if path.stat().st_size > MAX_PEM_BYTES:
                raise CatalogAuthError("Datei zu groß")
            contents.append(path.read_bytes())
    certs.check_and_store(hass, *contents)


class CatalogConfigFlow(ConfigFlow, domain=DOMAIN):
    """Markt oder Bonus hinzufügen."""

    VERSION = 1

    def __init__(self) -> None:
        """Ablauf beginnen."""
        self._markets: dict[str, str] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> CatalogOptionsFlow:
        """Optionen."""
        return CatalogOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Was soll eingerichtet werden?"""
        return self.async_show_menu(step_id="user", menu_options=[*MARKET_PROVIDERS, TYPE_BONUS])

    async def async_step_bonus(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """REWE Bonus aus eBons – ohne Konto und ohne Zertifikat."""
        await self.async_set_unique_id(TYPE_BONUS)
        self._abort_if_unique_id_configured()
        if user_input is None:
            return self.async_show_form(step_id="bonus", description_placeholders={"folder": DEFAULT_FOLDER})
        return self.async_create_entry(title="REWE Bonus", data={CONF_TYPE: TYPE_BONUS})

    async def async_step_rewe(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """REWE-Markt: Zertifikat nur abfragen, wenn noch kein gültiges da ist."""
        try:
            await self.hass.async_add_executor_job(certs.load_stored, self.hass)
        except CatalogAuthError:
            return await self.async_step_certificate()
        return await self.async_step_search()

    async def _async_certificate_errors(self, user_input: dict[str, Any]) -> dict[str, str]:
        try:
            await self.hass.async_add_executor_job(
                _import_certificate, self.hass, user_input[CONF_CERTIFICATE], user_input[CONF_KEY]
            )
        except (CatalogAuthError, ValueError):
            return {"base": "invalid_certificate"}
        return {}

    async def async_step_certificate(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Zertifikat und Schlüssel hochladen."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._async_certificate_errors(user_input)
            if not errors:
                return await self.async_step_search()
        return self.async_show_form(step_id="certificate", data_schema=CERT_SCHEMA, errors=errors)

    async def async_step_search(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Markt suchen."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                context = await self.hass.async_add_executor_job(certs.load_stored, self.hass)
                client = ReweClient(async_get_clientsession(self.hass), context)
                markets = await client.search_markets(user_input[CONF_QUERY].strip())
            except CatalogAuthError:
                errors["base"] = "invalid_certificate"
            except CatalogAccessDenied:
                errors["base"] = "access_denied"
            except CatalogError:
                errors["base"] = "cannot_connect"
            else:
                self._markets = {
                    str(m["wwIdent"]): " · ".join(
                        part
                        for part in (
                            m.get("name") or "REWE",
                            m.get("street"),
                            f"{m.get('zipCode') or ''} {m.get('city') or ''}".strip(),
                        )
                        if part
                    )
                    for m in markets[:50]
                }
                if self._markets:
                    return await self.async_step_select()
                errors["base"] = "no_markets"
        return self.async_show_form(
            step_id="search",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_QUERY): vol.All(TextSelector(), vol.Length(min=2, max=80))}),
                user_input,
            ),
            errors=errors,
        )

    async def async_step_select(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Markt auswählen."""
        if user_input is not None:
            market_id = user_input[CONF_MARKET_ID]
            await self.async_set_unique_id(market_id)
            self._abort_if_unique_id_configured()
            name, *rest = self._markets[market_id].split(" · ")
            return self.async_create_entry(
                title=f"{name} {rest[0]}" if rest else name,
                data={CONF_TYPE: TYPE_MARKET, CONF_PROVIDER: PROVIDER_REWE, CONF_MARKET_ID: market_id},
            )
        options = [SelectOptionDict(value=k, label=v) for k, v in self._markets.items()]
        return self.async_show_form(
            step_id="select",
            data_schema=vol.Schema(
                {vol.Required(CONF_MARKET_ID): SelectSelector(SelectSelectorConfig(options=options))}
            ),
        )

    async def async_step_aldi_sued(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """ALDI SÜD: kein Zertifikat, kein Konto. Nur den Markt bestätigen."""
        await self.async_set_unique_id(PROVIDER_ALDI_SUED)
        self._abort_if_unique_id_configured()
        if user_input is None:
            return self.async_show_form(
                step_id="aldi_sued",
                data_schema=vol.Schema(
                    {vol.Optional(CONF_SERVICE_POINT, default=DEFAULT_ALDI_SERVICE_POINT): TextSelector()}
                ),
            )
        service_point = (user_input.get(CONF_SERVICE_POINT) or DEFAULT_ALDI_SERVICE_POINT).strip()
        return self.async_create_entry(
            title="ALDI SÜD",
            data={CONF_TYPE: TYPE_MARKET, CONF_PROVIDER: PROVIDER_ALDI_SUED, CONF_SERVICE_POINT: service_point},
        )

    async def async_step_lidl(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Lidl: kein Zertifikat, kein Konto, keine weiteren Angaben."""
        await self.async_set_unique_id(PROVIDER_LIDL)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="Lidl", data={CONF_TYPE: TYPE_MARKET, CONF_PROVIDER: PROVIDER_LIDL})

    async def async_step_penny(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """PENNY: kein Zertifikat, kein Konto, bundesweite Angebote."""
        await self.async_set_unique_id(PROVIDER_PENNY)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="PENNY", data={CONF_TYPE: TYPE_MARKET, CONF_PROVIDER: PROVIDER_PENNY})

    async def _async_kaufland_stores(self, query: str) -> dict[str, tuple[str, str]]:
        stores = await kaufland.async_get_stores(kaufland.create_session(self.hass))
        return {
            s["n"]: (str(s.get("cn")), f"{s.get('sn')}, {s.get('pc')} {s.get('t')}")
            for s in kaufland.find_stores(stores, query)
        }

    async def _async_edeka_stores(self, query: str) -> dict[str, tuple[str, str]]:
        return await edeka.async_find_stores(async_get_clientsession(self.hass), query)

    async def _async_store_search(
        self,
        step_id: str,
        user_input: dict[str, Any] | None,
        find: Callable[[str], Awaitable[dict[str, tuple[str, str]]]],
    ) -> ConfigFlowResult:
        """Filiale suchen und zur Auswahl weitergehen."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                self._stores = await find(user_input[CONF_QUERY].strip())
            except CatalogError:
                errors["base"] = "cannot_connect"
            else:
                if self._stores:
                    return self._store_form(f"{step_id}_select")
                errors["base"] = "no_markets"
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_QUERY): vol.All(TextSelector(), vol.Length(min=2, max=80))}),
                user_input,
            ),
            errors=errors,
        )

    def _store_form(self, step_id: str) -> ConfigFlowResult:
        options = [
            SelectOptionDict(value=k, label=f"{name} · {address}")
            for k, (name, address) in list(self._stores.items())[:100]
        ]
        return self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema(
                {vol.Required(CONF_MARKET_ID): SelectSelector(SelectSelectorConfig(options=options))}
            ),
        )

    async def _async_create_store(self, provider: str, user_input: dict[str, Any]) -> ConfigFlowResult:
        """Gewählte Filiale anlegen."""
        market_id = user_input[CONF_MARKET_ID]
        await self.async_set_unique_id(f"{provider}_{market_id}")
        self._abort_if_unique_id_configured()
        name, address = self._stores[market_id]
        return self.async_create_entry(
            title=f"{name} {address.split(',')[0]}",
            data={CONF_TYPE: TYPE_MARKET, CONF_PROVIDER: provider, CONF_MARKET_ID: market_id},
        )

    async def async_step_kaufland(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Kaufland: Filiale suchen."""
        return await self._async_store_search("kaufland", user_input, self._async_kaufland_stores)

    async def async_step_kaufland_select(self, user_input: dict[str, Any]) -> ConfigFlowResult:
        """Kaufland: Filiale auswählen."""
        return await self._async_create_store(PROVIDER_KAUFLAND, user_input)

    async def async_step_edeka(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """EDEKA: Markt suchen."""
        return await self._async_store_search("edeka", user_input, self._async_edeka_stores)

    async def async_step_edeka_select(self, user_input: dict[str, Any]) -> ConfigFlowResult:
        """EDEKA: Markt auswählen."""
        return await self._async_create_store(PROVIDER_EDEKA, user_input)

    async def async_step_norma(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """NORMA: kein Zertifikat, kein Konto, keine weiteren Angaben."""
        await self.async_set_unique_id(PROVIDER_NORMA)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="NORMA", data={CONF_TYPE: TYPE_MARKET, CONF_PROVIDER: PROVIDER_NORMA})

    async def async_step_dennree(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """denns BioMarkt: kein Zertifikat, kein Konto, keine weiteren Angaben."""
        await self.async_set_unique_id(PROVIDER_DENNREE)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title="denns BioMarkt", data={CONF_TYPE: TYPE_MARKET, CONF_PROVIDER: PROVIDER_DENNREE}
        )

    async def async_step_globus(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """GLOBUS: Markthalle auswählen."""
        if user_input is not None:
            return await self._async_create_store(PROVIDER_GLOBUS, user_input)
        try:
            stores = await globus.async_get_stores(async_get_clientsession(self.hass))
        except CatalogError:
            return self.async_abort(reason="cannot_connect")
        self._stores = {code: ("GLOBUS", name) for code, name in stores.items()}
        return self._store_form("globus")

    async def async_step_aldi_nord(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """ALDI Nord: kein Zertifikat, kein Konto, keine weiteren Angaben."""
        await self.async_set_unique_id(PROVIDER_ALDI_NORD)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title="ALDI Nord", data={CONF_TYPE: TYPE_MARKET, CONF_PROVIDER: PROVIDER_ALDI_NORD}
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """Zertifikat ist abgelaufen oder fehlt."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Neues Zertifikat hochladen."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._async_certificate_errors(user_input)
            if not errors:
                return self.async_update_reload_and_abort(self._get_reauth_entry())
        return self.async_show_form(step_id="reauth_confirm", data_schema=CERT_SCHEMA, errors=errors)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Zertifikat von Hand tauschen."""
        entry = self._get_reconfigure_entry()
        if entry.data[CONF_TYPE] != TYPE_MARKET or entry.data.get(CONF_PROVIDER, PROVIDER_REWE) != PROVIDER_REWE:
            return self.async_abort(reason="nothing_to_reconfigure")
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._async_certificate_errors(user_input)
            if not errors:
                return self.async_update_reload_and_abort(entry)
        return self.async_show_form(step_id="reconfigure", data_schema=CERT_SCHEMA, errors=errors)


class CatalogOptionsFlow(OptionsFlowWithReload):
    """Optionen je Eintrag."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Je nach Art des Eintrags."""
        if self.config_entry.data[CONF_TYPE] == TYPE_BONUS:
            return await self.async_step_bonus()
        return await self.async_step_market()

    async def async_step_market(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Abstand der Abfragen und Merkliste."""
        if user_input is not None:
            await async_set_card(self.hass, user_input[CONF_CARD])
            terms = {t.strip().casefold(): t.strip() for t in user_input.get(CONF_WATCH, []) if t.strip()}
            return self.async_create_entry(
                data={CONF_INTERVAL: int(user_input[CONF_INTERVAL]), CONF_WATCH: list(terms.values())}
            )
        options = self.config_entry.options
        return self.async_show_form(
            step_id="market",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_INTERVAL, default=options.get(CONF_INTERVAL, DEFAULT_INTERVAL)): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_INTERVAL,
                            max=MAX_INTERVAL,
                            step=1,
                            unit_of_measurement="h",
                            mode=NumberSelectorMode.SLIDER,
                        )
                    ),
                    vol.Optional(CONF_WATCH, default=options.get(CONF_WATCH, [])): TextSelector(
                        TextSelectorConfig(multiple=True)
                    ),
                    vol.Required(CONF_CARD, default=card_enabled(self.hass)): BooleanSelector(),
                }
            ),
        )

    async def async_step_bonus(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ordner für eBons."""
        errors: dict[str, str] = {}
        if user_input is not None:
            folder = user_input[CONF_FOLDER].strip()
            path = Path(folder)
            if folder and not path.is_absolute() and ".." not in path.parts and not folder.startswith("."):
                await async_set_card(self.hass, user_input[CONF_CARD])
                return self.async_create_entry(data={CONF_FOLDER: path.as_posix()})
            errors[CONF_FOLDER] = "invalid_folder"
        return self.async_show_form(
            step_id="bonus",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_FOLDER, default=self.config_entry.options.get(CONF_FOLDER, DEFAULT_FOLDER)
                    ): TextSelector(),
                    vol.Required(CONF_CARD, default=card_enabled(self.hass)): BooleanSelector(),
                }
            ),
            errors=errors,
        )
