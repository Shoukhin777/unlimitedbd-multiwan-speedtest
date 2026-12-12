# UnlimitedBD MultiWAN Speedtest

Created and owned by Shoukhin.

Run bounded parallel application-payload downloads or uploads against explicitly authorized UnlimitedBD speed-test endpoints, with optional local source-address binding per lane.

## Quick start

Python 3.10 or newer; standard library only. Use a dedicated trusted local workspace. No installation into a live service is required.

The included example prints a plan without contacting a server. To perform an authorized measurement, configure actual permitted endpoints, set SPEEDTEST_TOKEN_A (and corresponding environment variables for other lane IDs) through a private secret mechanism, then run python tool.py example.json --execute. Clear the tokens after testing. Use HTTPS for remote origins. The original server is intentionally loopback-only.

```sh
python tool.py example.json
```

## Tests

```sh
python -m unittest -v
```

## AI and automation integration

Input: One to four operator-authorized root origins and lane IDs, optional local source addresses, direction and bytes per lane. Per-lane access token supplied in an environment variable for actual execution.

Output: Plan summary or measured per-lane payload bytes, elapsed time, successful-lane count and aggregate application-payload throughput.

Limitations: Source-address binding is not proof of a specific WAN path. No policy-routing changes, automatic ISP selection, public speed-test discovery or bandwidth aggregation for SMB. Maximum 8 MiB per lane, four lanes; no retries. HTTPS is required off loopback. Only execute on approved endpoints.

Use only authorized data and systems. Do not publish local inventories, credentials or configuration. This is a scoped v0.1 community implementation, not a certification of the original private deployment.

[project-metadata.json](project-metadata.json) · [llms.txt](llms.txt)

## Search topics

#Speedtest #Multiwan #NetworkPerformance #Bandwidth #HttpClient #Python #OpenSource #UnlimitedbdLabs #Automation

## License

MIT. See LICENSE.
