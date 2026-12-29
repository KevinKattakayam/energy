# Exact publication inventory

**PARTIAL.** The draft PR candidate has 33 tracked files retained and 116 proposed new files. The [staging allowlist](proposed_staging_manifest.txt) contains 119 modified and new paths. The owner decisions are recorded in [owner_review.md](owner_review.md).

Every proposed path is listed below. DEPRECATE identifies files already committed and retained as history. OWNER REVIEW REQUIRED files are included in this proposal pending the identified decisions. Prior private paths in the execution ledger have been redacted and the resulting ledger is classified INCLUDE. The inventory omits its own size and hash.

| Path | Classification | Bytes | SHA-256 |
|---|---|---:|---|
| `.github/workflows/tests.yml` | OWNER REVIEW REQUIRED | 887 | `d019857f5f69c609b38199b27eea03c1542f542e7ea2be9388f7055b44c5154d` |
| `.gitignore` | INCLUDE | 1442 | `4b03664b65eb7f2767dcffba98f7ab24f99276495085be2ced192e301bce9aeb` |
| `EXECUTION_LEDGER.md` | INCLUDE | 20468 | `2e314db9926469b56db39fec26d0a54228b6388e0e7d7a73418ba83cf8bf7a85` |
| `README.md` | INCLUDE | 24527 | `11c292337d00ab15216711ba7398748f6ea546d8097f73e95de5392acf8b66ef` |
| `data/processed/academic_complete.csv` | OWNER REVIEW REQUIRED | 5036857 | `91c6540f211994a3dec4b8e5c8d98d957c60d98e161e8fa576331eef71a625aa` |
| `data/processed/academic_vertex_ai.csv` | OWNER REVIEW REQUIRED | 1865308 | `7be8ad5bdc43bbb713f77bebb9fdc7f377ce339fff0d3fac526a4649aa859a52` |
| `data/processed/boys_hostel_complete.csv` | OWNER REVIEW REQUIRED | 5022021 | `169dd2aa59d8e02c1625f385c218f821f100c4018d624d434f3d5d5792447205` |
| `data/processed/boys_hostel_vertex_ai.csv` | OWNER REVIEW REQUIRED | 1864613 | `94529f2b34e024bae9a53a2b59b0dac04d11c4032943667ce7ae3f2b90bb433f` |
| `data/processed/dining_hall_complete.csv` | OWNER REVIEW REQUIRED | 5019624 | `eed78ca01cb255718bd95c4b48c9c5b916f15a4cd67ec2686fa6c00727328545` |
| `data/processed/dining_hall_vertex_ai.csv` | OWNER REVIEW REQUIRED | 1859151 | `83922a9f386d8117802c475e889ad8bc9075fb81354d31c2e89e1c445a777768` |
| `data/processed/facilities_complete.csv` | OWNER REVIEW REQUIRED | 4922275 | `3ed276e056415ae6bd4315a0e32a54f935680a471d1d17ad6e4f35569aa7706c` |
| `data/processed/facilities_vertex_ai.csv` | OWNER REVIEW REQUIRED | 1825842 | `27ba3e8d672f8797994f425e21650abce688251d61c45b8199fdaad48226f34f` |
| `data/processed/girls_hostel_complete.csv` | OWNER REVIEW REQUIRED | 4940146 | `50d0345bda59bc2712aa4805192c2e96917acba7810c0172b28bc6b515b59942` |
| `data/processed/girls_hostel_vertex_ai.csv` | OWNER REVIEW REQUIRED | 1818484 | `d924c39bb505b8e44a2af032caf6ecb827b4e95e8c1a454f33fd5308c737ae8e` |
| `data/processed/lecture_hall_complete.csv` | OWNER REVIEW REQUIRED | 3031820 | `7d959e958741fd5dce9e0060a4a91ce4bcf56e3af37bc14969bdb5c7605850c6` |
| `data/processed/lecture_hall_vertex_ai.csv` | OWNER REVIEW REQUIRED | 1129459 | `531aadb88c7aec7888899e0483be196ca302d35f47d6bf0d06ec17b4e8d4b142` |
| `data/processed/library_complete.csv` | OWNER REVIEW REQUIRED | 4931305 | `c43b112a687feabc10a982f441f2c2e1eb26d0bcd55f110edbd0a213921fd61f` |
| `data/processed/library_vertex_ai.csv` | OWNER REVIEW REQUIRED | 1818647 | `625cb7386b1253df1fef098aba7abf155a8155141a76ef5139d3c2df4851a835` |
| `docs/screenshots/backtesting-desktop.png` | INCLUDE | 128682 | `0827ae0015d18ea522ae27cf1f2dbda86c2e15c0a96ce99c3a8d08a8934a61da` |
| `docs/screenshots/data-quality-desktop.png` | INCLUDE | 118526 | `7b1359c01d1c4775dbef548d9181d03651b88b8fd2e9b00bf4fd4b922fc47726` |
| `docs/screenshots/energy-scenarios-desktop.png` | INCLUDE | 90490 | `48ce3d07b2cc8d7b563f8519ec6d13fc9faac9a50376ecb4d334fe952e7ca5fc` |
| `docs/screenshots/forecast-desktop.png` | INCLUDE | 137008 | `0d966ca0ff1e1074eb84c1f442ae3d0327720478b5556f33b6033b64f2c2ff42` |
| `docs/screenshots/forecast-mobile.png` | INCLUDE | 74464 | `70b36820370a9566972c1665ce9356fcd58247ccac5d1450e313133ed929b846` |
| `docs/screenshots/model-performance-desktop.png` | INCLUDE | 82929 | `c0d771df421ab46c628bf3effb030c411e513cf3602a3b53aa498dfcbcbeaa54` |
| `docs/screenshots/overview-desktop.png` | INCLUDE | 119158 | `7b2bdff8a29000c393f6e9ff7fc62a12ea945c519258ee2b1e37779f789979d1` |
| `docs/screenshots/peak-demand-desktop.png` | INCLUDE | 96878 | `b66b75e4ccfef911093d69f9ac57bde9f0c6edab6eca9105e2fef65e0efe6bd7` |
| `download.py` | DEPRECATE | 6134 | `8c5cf0cc43e40f442a66056480af29816273095c77e3482d6f4931fca518d057` |
| `fix_data.py` | DEPRECATE | 3003 | `ce942a0a86ac6a1530e95842ded2c1f7033309675b8ec471e550b895b475efe6` |
| `fix_test.py` | DEPRECATE | 961 | `b70aadb09d18114ad659eee1e499b2530a594563bc33e37b7b143ea4d067873b` |
| `fix_timestamps.py` | DEPRECATE | 1216 | `bd51ffdcfddb0257b21ffe24a0e3218687551c404fba0ffbc8509bce544f318d` |
| `models/VERTEX_AI_INTEGRATION.txt` | DEPRECATE | 4702 | `930976cb7fd8d463018f5a504678ecc708271834d06ec5f7594c1e52ba3c91bb` |
| `models/academic_insights.json` | DEPRECATE | 714 | `d9a382d9312d1cfc4f73e242e4295b125fad0701ed500c1697a78d1d88bb34cd` |
| `models/boys_hostel_insights.json` | DEPRECATE | 725 | `bac7b6c4b2c56cc0f1e380d513c07cff50f1c95ff2eb5fd3a856bee4fd27ef3e` |
| `models/dining_hall_insights.json` | DEPRECATE | 727 | `5c179e614c78081ba23d7152fe6947580b7649881a626f9da2f34f83e7e8dee7` |
| `models/facilities_insights.json` | DEPRECATE | 725 | `5aaf53a2bdaa559e3ee0ebf8c4672d673f78b79af5ba4c66741c5630cbff5da9` |
| `models/girls_hostel_insights.json` | DEPRECATE | 727 | `58d8c79a09b10d9af5f648c2733bf5f406228952f9d27182d764171af7c23811` |
| `models/lecture_hall_insights.json` | DEPRECATE | 235 | `7b077f100a8725ae529edf422da90447c04755ef875131028f7f3859c427b26a` |
| `models/library_insights.json` | DEPRECATE | 981 | `be0b279e080f731c4478c278da22933c102f055b5a87724c2082ebb8eaebb390` |
| `models/training_summary.csv` | DEPRECATE | 333 | `9897c9bfb03d32d931caa432e723957f65544fc6b47800880326af30800e770d` |
| `pytest.ini` | INCLUDE | 27 | `c809c969ec7e11b9ff37784e9c6fcc0b7c5148d168e18b05aed797e03fbd6ead` |
| `reports/benchmark.json` | INCLUDE | 21720 | `f508336918eb342090d1f832876839e8da757dcf1bd402ad8ad976b38930490e` |
| `reports/data_quality.json` | INCLUDE | 30388 | `1028d0f6d9414d93773cce4283d9572797173b95afcab91323974e5577425312` |
| `reports/data_quality.md` | INCLUDE | 1122 | `4a6748d86176b980b151969b9f7561f9f28a14a071f58a587c5dcf0b8dfbd73d` |
| `reports/forecast_uncertainty.json` | INCLUDE | 16095 | `f5f9b4fa3b2b7f47d9f1cc4e0dde256fcd9fca81895a4f02689bd79429486032` |
| `reports/peak_demand_evaluation.json` | INCLUDE | 13621 | `71c6c7370f09b1c6632714910412cb9e253e05204d76e88928873ed5b4d98f0f` |
| `reports/phase3/ablation_results.json` | INCLUDE | 26273 | `107973003c55c02cfa9b429d9a891d864dd09ae33ba104384ee20c4bef1c94b0` |
| `reports/phase3/ablation_summary.csv` | INCLUDE | 1154 | `4f7b5020e2470eb76b8424b0e3503a4b9f2238a47036468580e485a267d5a616` |
| `reports/phase3/analysis_manifest.json` | INCLUDE | 305 | `f85c6ba532e86bea6294c2a622e8a2fe15151900de03898f8cacb6c7f9c19a01` |
| `reports/phase3/backtest_manifest.json` | INCLUDE | 4593 | `776ffba8eee69b65dd9c443969759de6a6a24b760abc704d73e36dde0c190654` |
| `reports/phase3/backtest_results.json` | INCLUDE | 670933 | `e25e41f4e4d4254cdc2f77cedbbc93489681b79824e8cb20bde39bcdcd14056c` |
| `reports/phase3/backtest_summary.csv` | INCLUDE | 4360 | `aaff1ba2051573989458178594c822550bebc4554baaa8c4697358e0354b11df` |
| `reports/phase3/combined_ablation_results.json` | INCLUDE | 31511 | `2896fd1ce781517704fbe5b0197c3e3ec19cd9fcc7e16ebba9339ef8999f4ba9` |
| `reports/phase3/combined_backtest_summary.csv` | INCLUDE | 6668 | `e5b8fc3c2e1a3af50334aed21978d78f17ee0c4c7f829d5622703fd6640a185b` |
| `reports/phase3/combined_fold_metrics.csv` | INCLUDE | 27057 | `54890de765727e49135fcd80f3cc0b6d889413d2d122471032a52e35bc784fd5` |
| `reports/phase3/combined_model_comparison.csv` | INCLUDE | 115648 | `70c1643209a4ea02b9ca60aa68a34801a990ef24f3ae987a56aec51bc7571c92` |
| `reports/phase3/combined_peak_event_benchmark.json` | INCLUDE | 115045 | `ff6621431ba21fb8c6b4b8d6aea2667da1476317211950fb3187bc89a53421a7` |
| `reports/phase3/combined_summary.json` | INCLUDE | 18594 | `10b23c39728fde174f738bbdf0cea3c2d2a3f79f80fee61ffac8905108364f4a` |
| `reports/phase3/combined_uncertainty_comparison.json` | INCLUDE | 643360 | `787c00adc0a25b31cba700714f4e36616f47f4b9ec1e733185b04d16f439deb8` |
| `reports/phase3/evaluation_scope.json` | INCLUDE | 11738 | `9db9cf1cc831e98b4ac5d9e04bc1d3bd0b49d0d1585e405e648fb628cb001be3` |
| `reports/phase3/fold_metrics.csv` | INCLUDE | 21938 | `7537249c6e0ef8eb8a174bf491ef04fc6eecc102c32487cd767944ab9a4c6d5a` |
| `reports/phase3/forecast_stability.json` | INCLUDE | 13856 | `53db8a66c6556f8f90d34f8733675796171a15dffce0fd2ec663eee82b5199a3` |
| `reports/phase3/full_execution_manifest.json` | INCLUDE | 4594 | `93d76721171ec7054cf1c6a19af9753dd307b7304c0b49050a427c93e714adf4` |
| `reports/phase3/implementation_audit.md` | INCLUDE | 2970 | `f28b15614f78c5e636993c87c367fb689e711a0823a46bdd17c39b91bac8888b` |
| `reports/phase3/model_comparison.csv` | INCLUDE | 95998 | `43cde1a9ba08d582198bb5bf7532bce70e2fc8dee0f3722fed83cf60b0276a41` |
| `reports/phase3/peak_event_benchmark.json` | INCLUDE | 95536 | `e4b980d902f3b86535752a29b316adb1a36644492f9e7a1460e4082ad247b578` |
| `reports/phase3/peak_probability_reliability.json` | INCLUDE | 32031 | `5ee74a50edea9cfde943bed82eaef17bfd200ffe9152e5dd2c38a804afda68b4` |
| `reports/phase3/public_analysis_manifest.json` | INCLUDE | 706 | `36f4b0e829e845f37114d38b9ef60f0d83467de76f79100be3ae9c3008cf6ef8` |
| `reports/phase3/release_acceptance.md` | INCLUDE | 3801 | `dfbb323f7294b66dcb404dd47c09118a9e370cbf35731b01341d8c2e8af41356` |
| `reports/phase3/reliability_analysis.json` | INCLUDE | 78139 | `9332b8a89bb8923d7138f1fd2f586232ef1f9c6081fe84cbcd4be5e8bdaba2e2` |
| `reports/phase3/supplemental/coverage_plan.json` | INCLUDE | 9824 | `fde3723c0930c08d4e1ad5119ad2f887793458f9032c81f22a9a3897e0f58f79` |
| `reports/phase3/supplemental/fold_metrics.csv` | INCLUDE | 2722 | `1b0ec51ef21fbe3b70a7d1d828f958ba4b0dac15faf7781b4bd5cd9c34eaeca5` |
| `reports/phase3/supplemental/results.json` | INCLUDE | 264065 | `e1810c61a5fb0a514c88d1bdb14ccf37d39171defb51051eb050988ef0caa334` |
| `reports/phase3/supplemental/run_status.json` | INCLUDE | 168 | `eae155e39667e0b2d93c3fb3c66fe9da7d2c7b3c2c1345ac9c2615107055e420` |
| `reports/phase3/uncertainty_comparison.json` | INCLUDE | 536489 | `4fd6ce116bed585f67beeb9d6e0a778127a5c7540ef56840fc8d2f25000ad0b9` |
| `reports/phase3/uncertainty_summary.csv` | INCLUDE | 32630 | `c8e49b3ecf5e760a3b39a645b710c3322c2d5eacc7f64c0338111c76c94b9a65` |
| `reports/predictions/academic_step1.csv` | INCLUDE | 98072 | `7ba5e627113e1e666e1aed9a6f55144eb0a5c8f60bd3d04a8c4c7272fc923266` |
| `reports/predictions/boys_hostel_step1.csv` | INCLUDE | 86479 | `5281482c92b4e3cc90b739053374c2a24240a364a36e196f8a7de44c21c7ddad` |
| `reports/predictions/dining_hall_step1.csv` | INCLUDE | 85711 | `55f572a844344cd4f610eaf54a6d8ade8cdc22785d197fda5a0f2715f212fc8c` |
| `reports/predictions/facilities_step1.csv` | INCLUDE | 80497 | `0d99779018a177fcef591baf4b3fea4df9d48534c4b16957b0e7e3d7167f49b9` |
| `reports/predictions/girls_hostel_step1.csv` | INCLUDE | 80777 | `4a7bdc52d10252d9c41c192dfbe9f5642638fad308704f85a01833aba3919a57` |
| `reports/predictions/lecture_hall_step1.csv` | INCLUDE | 39054 | `a5cd5174471334303278695a0a303fa12af6049ecd25d9e2181009b63f73244f` |
| `reports/predictions/library_step1.csv` | INCLUDE | 80564 | `a1f62cf92fe03a289f082566ef863000cac7c389578d0bbc25bead5c271104fa` |
| `reports/provenance/lecture_hall_investigation.md` | INCLUDE | 1721 | `5450d9ac495fc4c40f79e242833321de77489a369d949cf5e016a777870e15c6` |
| `reports/provenance/lecture_hall_statistics.json` | INCLUDE | 1528 | `2621ba402edff13f1228315568560073ae5cd2e3a2bfab96555591308296b799` |
| `reports/provenance/publisher_metadata.json` | OWNER REVIEW REQUIRED | 4274 | `60c8a4bd8320ac6b18751cf409ee3e770db0217dcb676795d6a292c8ba135c0c` |
| `reports/provenance/source_manifest.json` | INCLUDE | 5095 | `d30d706bf9dedc72f3ce78b7d4220f836905955ba526a92a341fbdf9e5674bf8` |
| `reports/provenance/source_verification.md` | INCLUDE | 3862 | `8574682892560091b374980a3476e76f39c6a2831d63593fa2175eedc31317ae` |
| `reports/raw_data_quality.json` | INCLUDE | 14755 | `62b194a50504c81b2e9d4f02c114b2bf92689ef30e33884d5794d74f575b8d6c` |
| `reports/raw_processed_comparison.json` | INCLUDE | 5019 | `48f4f549b27deb39f8a9f2442f39b7ac92cd343b90b0c9268f7ce91ca8f37624` |
| `reports/release/browser_acceptance.md` | INCLUDE | 1690 | `9177225de5ff68c79f7870af491b65ada70cce2663eec4085ace9899c68c078e` |
| `reports/release/dependency_audit.json` | INCLUDE | 21631 | `fdb77bb4d79dc3ef75a668e2cf1b3f894da8250f07e3b0d20907be66cf25741b` |
| `reports/release/final_browser_acceptance.md` | INCLUDE | 2943 | `228a97f694c5e586b099a98f16075bc5d33ee8d95d4185539d8f84963d5125fc` |
| `reports/release/final_correctness_audit.md` | INCLUDE | 2232 | `b81d40a73bc545ec26a04bffab953d8584d00fc145f1aaaef3e0594bc187ee38` |
| `reports/release/final_dependency_audit.json` | INCLUDE | 9058 | `4ca999ba29465c2f1e97d39411ed76d2c16833bb619e8fc667c5bc73f60bbe33` |
| `reports/release/final_publication_acceptance.md` | INCLUDE | 4272 | `01f006ec2acf4d75d92c7e87835ad2916b531566dc7dd5fb00096b022101017e` |
| `reports/release/final_publication_inventory.md` | INCLUDE | self | self |
| `reports/release/final_reproducibility_report.md` | INCLUDE | 3810 | `e983fac8291f129991e5f25919252d3ed6122eb19f16cd3aeb0eb4b00ed4da12` |
| `reports/release/forecast_contract_verification.json` | INCLUDE | 1936 | `065ff1990c6fe9a3e4de2578cee3a4387e4c9176987c9c1dfb230edd8416b23f` |
| `reports/release/model_generation_manifest.json` | INCLUDE | 122516 | `9b2bdb2db56d555a8b2073d5787827eda7f124808f5ba0cdcaf7c958000257cf` |
| `reports/release/owner_review.md` | INCLUDE | 3562 | `5b7a67bffbba0ecc8ad331c757a3cd3a87edfcbfd857699ec0c1f0d8bd490473` |
| `reports/release/proposed_pull_request.md` | INCLUDE | 2952 | `a46800bada9aac9385c1c4b4ba6c4ab2b7332fc805ae41b8699f945e5bf45b46` |
| `reports/release/proposed_staging_manifest.txt` | INCLUDE | 4312 | `a079a1a873ae424eaa99638ccad672038ced777d0c6c9008b3d6694cb0d5c5b1` |
| `reports/release/release_acceptance.md` | INCLUDE | 5672 | `5ba442e134ce7ee3454cd2e44b111e9a7f69a9f07d134edefc85182be393b9fd` |
| `reports/release/reproducibility_report.md` | INCLUDE | 1451 | `3fab16c5b5b66e0c1c915ccba2ffcfe8e84b6a7d1ad1b1505d61eb4ea4e50285` |
| `reports/release/security_review.md` | INCLUDE | 2834 | `1b553155991369278c8ce86edf99a12acb7a2b734c304f0ee8269783c9196063` |
| `reports/release/static_analysis.md` | INCLUDE | 2333 | `0bfee30591978394044e35c7237bab2241f64fcdb9f391a6bc6cb310449cd1d2` |
| `reports/run_status.json` | INCLUDE | 192 | `b7128535bd1d3829c929e3c580835046de149cb41f61df6d38eebf09774ad6aa` |
| `reports/temporal_admission.json` | INCLUDE | 2360 | `1f904920349d93cd88d09e60640e44230f7a5c485d7cf01271146eba3a738bb5` |
| `reports/temporal_benchmark.json` | INCLUDE | 144243 | `be58d1d854ca25c48efb14dc5e8e9273e60a4e9bd6034df9c5d1b3e5dbba174a` |
| `reports/temporal_benchmark.md` | INCLUDE | 4120 | `d4eb6de8b0667cc2c97ec20251ccb278019e3a987c045c03ca5c2291ab7d19a2` |
| `reports/temporal_run_status.json` | INCLUDE | 172 | `afb3996d04b12aa84673068eaf535eed593057c3fab40ee91fb5bccedd8cc0f2` |
| `requirements.txt` | INCLUDE | 162 | `92b350d6e1b0d89722c6c991b19f0f5f7a06cea870fc4a1552a7025bcc1164fb` |
| `src/dashboard/app.py` | INCLUDE | 19225 | `82fc596312716569042ba0c6d3b8ad8b21c87ec98d6162551cf9f3d309f29468` |
| `src/data/load_data.py` | DEPRECATE | 13794 | `4af1b85a37be3471d179486ac0f128a9e005d26a32ab663b004b6cb760c2d94e` |
| `src/forecasting/__init__.py` | INCLUDE | 82 | `936e88235b10ab347ac7330a299c868596f58f3c05bac2ee7ae3349e49bda082` |
| `src/forecasting/admission.py` | INCLUDE | 2037 | `adcca6a3499e7a3bc60f045bcafce7bcbe37e68b4c6c7834e0fb975d59195fa5` |
| `src/forecasting/artifacts.py` | INCLUDE | 2144 | `e04b96c4f22d32c56d370169cae22afad0d78e82d2dc8b165baf1b74bf076890` |
| `src/forecasting/audit.py` | INCLUDE | 5071 | `7268b90188111243b6e50323954f53807565031a744fc18466ca25902e7e5029` |
| `src/forecasting/data.py` | INCLUDE | 1081 | `bfdd334c62355a869dbe245c48c140fffcdeb2c54ee2939f1c2cfe0e1cec2117` |
| `src/forecasting/energy.py` | INCLUDE | 459 | `dbc55d4f7c5a0a909946d03deb4683a2b121618588662180d0c99de3bbeef2ac` |
| `src/forecasting/evaluation.py` | INCLUDE | 901 | `096f57d3f97c0a6db32843002c9e3b23e6c6c170452aab23d5ee170a83ec7019` |
| `src/forecasting/features.py` | INCLUDE | 1250 | `8ebe635bbcaf331a06e082ecd187ea92e7263bf9a2d7afa434f8d65d1ec0ca21` |
| `src/forecasting/forecast_service.py` | INCLUDE | 8776 | `b4e12d87493f6b1b3114879fca70d79cc263b75f282ec68dcc6ed438a19240ea` |
| `src/forecasting/phase3_analysis.py` | INCLUDE | 4398 | `27a50d22babe17d2c403a64c8d06a1caf7abf32e72a306edf4e3784442dbcbdc` |
| `src/forecasting/phase3_backtest.py` | INCLUDE | 26167 | `777946d915aba16d9e7c7d6514508746e6651b474cea2258e432b8ad524a4873` |
| `src/forecasting/phase3_report_guard.py` | INCLUDE | 4079 | `7ad648e9630d44d4e6b8a63d23715e62ae24614a9d10f9d01bf9ba3dac6fee13` |
| `src/forecasting/phase3_reporting.py` | INCLUDE | 393 | `e6569f61d2ae516451c44e96ed2662bc7c1e05e609bc17526e5c7bbe1d1ff157` |
| `src/forecasting/phase3_summary.py` | INCLUDE | 5974 | `74f1afc46bd8a5c7515ba957c47cea9ecc4277ecfa6b53ada662e16cdf89316f` |
| `src/forecasting/phase3_supplemental.py` | INCLUDE | 1883 | `6adccba586b8241e30abe3e62cf94d7cd2596691eade1b9c2672252894382a08` |
| `src/forecasting/phase3_supplemental_legacy.py` | INCLUDE | 6611 | `c6e9fe49994c3731e41ca99aab3c437dec4864e102fe10517877defa95181c5b` |
| `src/forecasting/predict.py` | INCLUDE | 2058 | `ecd43978bc1e9190467cac5225a7860e192e4eb4ca4661ed25c32a8d6ac05aec` |
| `src/forecasting/provenance.py` | INCLUDE | 1079 | `1b6398a6cf5d07fdba03c19247e8c73cf05507b5292553411f308b9240caf117` |
| `src/forecasting/raw_audit.py` | INCLUDE | 8085 | `d2922aecc60b4d3c6a42f0774a99140ceb71da67304621fd5de31a01e73a8e0f` |
| `src/forecasting/raw_ingestion.py` | INCLUDE | 909 | `d8ce3bc1c9f6e8b3de26f84aa0dbd96eecb2a694eb2de85c9a6a39f1ad4635ac` |
| `src/forecasting/reconstruct.py` | INCLUDE | 2742 | `bb5354b1c0a321b9325de15c3a916dbdbd616c49353c1a1144d71db7c80b641c` |
| `src/forecasting/reliability.py` | INCLUDE | 1124 | `39bd26b3476790e13abde7dfc81fa0490b2094906c7bfb1abb920f6cb4b43293` |
| `src/forecasting/research_generation.py` | INCLUDE | 20753 | `49e0b7308521e050c143af28844eb85155bfdc439f1d7df86687d34c2284a0a5` |
| `src/forecasting/source_manifest.py` | INCLUDE | 3931 | `6618d2d20347228ab483ffebacfab3dd9fe89ee37a68312e8b8d2c1a8169014f` |
| `src/forecasting/temporal_data.py` | INCLUDE | 1582 | `edcc1378ed0721fdd3ef5f61113a83f0550818018d956d478e7cf2cfcbce5664` |
| `src/forecasting/temporal_features.py` | INCLUDE | 2077 | `6f2aad710f484d078ee1f706b6f307d9445d4ccf00d4e443139455ada5f0aa44` |
| `src/forecasting/temporal_predict.py` | INCLUDE | 4656 | `f8eee86e34a2f951e1f51bab80b5a11ed4f25ccb914e8973d217ce4f6a197a96` |
| `src/forecasting/temporal_train.py` | INCLUDE | 9816 | `522148734b5ebd860689c47d66c13e98a069d2da6fbb76f986b6f1c20d09f239` |
| `src/forecasting/train.py` | INCLUDE | 5031 | `4a8d5ad95b3a193fdbfb0b6bc5a7a622a9cf8ddaec7349c1f061d7b31e8dcb5e` |
| `src/models/train_with_vertex_ai.py` | DEPRECATE | 22461 | `e092d0d16682436c600f2c878008241b7648ac7e5ce97db162239d167f7d18fc` |
| `tests/test_forecasting_contract.py` | INCLUDE | 5923 | `225b6d470e9eafbbbe7d424ab95e813a6f9e61066cb24eb77ab567d796cec50e` |
| `tests/test_phase2.py` | INCLUDE | 9818 | `d1c02f4cf48c0078986b948ed7ea1193b43c47cb5db5c3611e7bda2f2a1f4090` |
| `tests/test_phase3.py` | INCLUDE | 9765 | `bfc9324a27c93eef10eb6387d3e6a961ce0ec6001a044847cac75577774fde76` |
| `tests/test_phase4.py` | INCLUDE | 13185 | `3d0fba7e04606e0a34a6a975d7e1696ebc3438bbfb8749524cef77cb8cc3ac83` |
| `validate.py` | DEPRECATE | 10515 | `8ffaae8e9842badef23c2a4562a294ce71f8091730ecd1ff94bd53c921674e7f` |

## Excluded local files

The local exclusion CSV lists 61,067 paths with sizes and reasons. It stays outside the publication tree. Git ignore rules leave existing tracked files in place.

| Exclusion group | Files | Bytes |
|---|---:|---:|
| Byte-identical copy of combined_summary.json, preserved locally | 1 | 18594 |
| Intermediate run or checkpoint | 251 | 13231909 |
| Large generated prediction output | 30 | 13422985 |
| Local Python environment | 60549 | 3473265219 |
| Local cache or generated configuration | 64 | 763986 |
| Local model output or binary | 115 | 2532801 |
| Local reconstruction | 2 | 1749 |
| Publisher raw source, archive or extracted data | 53 | 2239678406 |
| Superseded inventory, preserved locally | 2 | 14695 |
