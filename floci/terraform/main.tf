# Same azurerm resources as ../terraform, pointed at floci-az (free local emulator).
# Real Azure: remove metadata_host + skip_* and use real subscription/credentials.
terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}
provider "azurerm" {
  features {}
  subscription_id                 = "00000000-0000-0000-0000-000000000000"
  tenant_id                       = "00000000-0000-0000-0000-000000000000"
  client_id                       = "00000000-0000-0000-0000-000000000000"
  client_secret                   = "floci"
  metadata_host                   = "localhost:4577"
  resource_provider_registrations = "none"
  skip_provider_registration      = true
}
resource "azurerm_resource_group" "rg" {
  name     = "rg-secure-supply-chain"
  location = "eastus"
}
resource "azurerm_container_registry" "acr" {
  name                = "acrsecuresupply"
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  sku                 = "Basic"
  admin_enabled       = true
}
resource "azurerm_kubernetes_cluster" "aks" {
  name                = "aks-secure-supply"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  dns_prefix          = "aks-secure-supply"
  default_node_pool {
    name       = "default"
    node_count = 1
    vm_size    = "Standard_B2s"
  }
  identity {
    type = "SystemAssigned"
  }
}
output "acr_login_server" {
  value = azurerm_container_registry.acr.login_server
}
output "kube_config_raw" {
  value     = azurerm_kubernetes_cluster.aks.kube_config_raw
  sensitive = true
}
