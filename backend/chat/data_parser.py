"""
Data parser for MCP tool results.
Parses raw text responses into structured data for the frontend.
"""
import re
from typing import Any
from .logger import get_logger

logger = get_logger("data_parser")


def parse_product_list(raw_text: str) -> list[dict]:
    """Parse product list from MCP response into structured data."""
    products = []
    
    # Pattern to match product entries like:
    # [MON-0051] 24-inch Monitor - Model A
    #   Category: Monitors | Price: $234.52 | Stock: 80 units
    pattern = r'\[([A-Z]+-\d+)\]\s+(.+?)\n\s+Category:\s+(\w+)\s+\|\s+Price:\s+\$([0-9,.]+)\s+\|\s+Stock:\s+(\d+)\s+units'
    
    matches = re.findall(pattern, raw_text)
    
    for match in matches:
        sku, name, category, price, stock = match
        products.append({
            "sku": sku,
            "name": name.strip(),
            "category": category,
            "price": float(price.replace(",", "")),
            "stock": int(stock),
            "type": "product"
        })
    
    logger.info(f"Parsed {len(products)} products from raw text")
    return products


def parse_product_detail(raw_text: str) -> dict | None:
    """Parse single product detail from MCP response."""
    # Pattern for detailed product info
    lines = raw_text.strip().split('\n')
    product = {}
    
    for line in lines:
        if line.startswith('SKU:'):
            product['sku'] = line.split(':', 1)[1].strip()
        elif line.startswith('Name:'):
            product['name'] = line.split(':', 1)[1].strip()
        elif line.startswith('Category:'):
            product['category'] = line.split(':', 1)[1].strip()
        elif line.startswith('Price:'):
            price_str = line.split(':', 1)[1].strip().replace('$', '').replace(',', '')
            product['price'] = float(price_str)
        elif line.startswith('Stock:'):
            stock_str = line.split(':', 1)[1].strip().split()[0]
            product['stock'] = int(stock_str)
    
    if product:
        product['type'] = 'product'
        return product
    return None


def parse_order_list(raw_text: str) -> list[dict]:
    """Parse order list from MCP response."""
    orders = []
    
    # Pattern for orders
    pattern = r'Order\s+([a-f0-9-]+).*?Status:\s+(\w+).*?Total:\s+\$([0-9,.]+)'
    matches = re.findall(pattern, raw_text, re.DOTALL | re.IGNORECASE)
    
    for match in matches:
        order_id, status, total = match
        orders.append({
            "order_id": order_id,
            "status": status,
            "total": float(total.replace(",", "")),
            "type": "order"
        })
    
    return orders


def parse_customer_info(raw_text: str) -> dict | None:
    """Parse customer information from MCP response."""
    customer = {}
    lines = raw_text.strip().split('\n')
    
    for line in lines:
        if 'Customer ID:' in line:
            customer['id'] = line.split(':', 1)[1].strip()
        elif 'Name:' in line:
            customer['name'] = line.split(':', 1)[1].strip()
        elif 'Email:' in line:
            customer['email'] = line.split(':', 1)[1].strip()
        elif 'Role:' in line:
            customer['role'] = line.split(':', 1)[1].strip()
    
    if customer:
        customer['type'] = 'customer'
        return customer
    return None


def parse_tool_result(tool_name: str, raw_result: str) -> dict:
    """Parse tool result based on tool name and return structured data."""
    parsed_data = {
        "raw": raw_result,
        "type": None,
        "data": None
    }
    
    try:
        if tool_name in ['list_products', 'search_products']:
            products = parse_product_list(raw_result)
            if products:
                parsed_data["type"] = "products"
                parsed_data["data"] = products
                
        elif tool_name == 'get_product':
            product = parse_product_detail(raw_result)
            if product:
                parsed_data["type"] = "product"
                parsed_data["data"] = product
                
        elif tool_name == 'list_orders':
            orders = parse_order_list(raw_result)
            if orders:
                parsed_data["type"] = "orders"
                parsed_data["data"] = orders
                
        elif tool_name == 'get_order':
            parsed_data["type"] = "order"
            parsed_data["data"] = {"raw": raw_result}
            
        elif tool_name in ['get_customer', 'verify_customer_pin']:
            customer = parse_customer_info(raw_result)
            if customer:
                parsed_data["type"] = "customer"
                parsed_data["data"] = customer
                
        elif tool_name == 'create_order':
            parsed_data["type"] = "order_confirmation"
            parsed_data["data"] = {"raw": raw_result}
            
    except Exception as e:
        logger.error(f"Error parsing {tool_name} result: {e}")
        
    return parsed_data


def process_tool_calls(tool_calls: list[dict]) -> list[dict]:
    """Process all tool calls and return parsed structured data."""
    processed = []
    
    for call in tool_calls:
        tool_name = call.get("tool")
        raw_result = call.get("result", "")
        arguments = call.get("arguments", {})
        
        parsed = parse_tool_result(tool_name, raw_result)
        
        processed.append({
            "tool": tool_name,
            "arguments": arguments,
            "parsed": parsed
        })
    
    return processed
