import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class RescueDashboard extends Component {
    static template = "rescue_cart_dashboard.Dashboard";

    setup() {
        this.state = proxy({ data: null });
        this.orm = useService("orm");
        this.action = useService("action");
        onWillStart(() => this.load());
    }

    async load() {
        this.state.data = await this.orm.call("rescue.dashboard", "get_data", []);
    }

    async recover() {
        const next = await this.orm.call("rescue.dashboard", "action_recover_abandoned", []);
        await this.action.doAction(next, { onClose: () => this.load() });
    }

    openOrder(orderId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "sale.order",
            res_id: orderId,
            views: [[false, "form"]],
        });
    }

    openProduct(productId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "product.product",
            res_id: productId,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("rescue_cart_dashboard.dashboard", RescueDashboard);
