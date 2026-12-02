# Live QCipher request inbox

The English and German homepages send requests to the `qcipher-requests-gwc`
Azure Function. The function and table storage are in Germany West Central, in
the `rg-qcipher-requests-gwc` resource group. The function uses its managed
identity to write to the `requests` table and exposes no public read route.

## Read requests

In the Azure portal, open **qcipherrequestsgwc** → **Storage browser** →
**Tables** → **requests**. Sign in with an Azure account authorized to read
the table and select **Microsoft Entra user account** for authentication. An
Azure administrator can give teammates **Storage Table Data Reader** on the
table. To navigate there in the portal, they also need **Reader** on the
storage account or an enclosing scope.

From an authorized Azure CLI session:

```sh
az storage entity query --account-name qcipherrequestsgwc --table-name requests \
  --auth-mode login --filter "PartitionKey eq 'contact'"
```

## Update the receiver

Set `QCIPHER_TABLE_ENDPOINT` to the account’s HTTPS table endpoint and give the
function’s managed identity **Storage Table Data Contributor** on the inbox
table. Allow `https://qcipher.de` and `https://www.qcipher.de` in the function
app’s CORS settings. The app verifies the origin of incoming browser requests.

From the repository root:

```sh
archive=$(mktemp -d)/qcipher-requests.zip
zip -j "$archive" server/azure/function_app.py server/azure/host.json server/azure/requirements.txt
az functionapp deployment source config-zip --resource-group rg-qcipher-requests-gwc \
  --name qcipher-requests-gwc --src "$archive" --build-remote true
```
